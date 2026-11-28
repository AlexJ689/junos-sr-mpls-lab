"""Create the NetBox records for the three-router demo."""

import os
from pathlib import Path

import yaml
from dcim.models import Device, DeviceRole, DeviceType, Interface, Manufacturer, Site
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from extras.models import Tag
from ipam.models import IPAddress
from users.models import ObjectPermission, Token, User


def inventory_vars(relative_path):
    return yaml.safe_load((Path("/lab/inventory") / relative_path).read_text())


@transaction.atomic
def seed():
    site, _ = Site.objects.get_or_create(slug="sr-mpls-lab", defaults={"name": "SR-MPLS Lab"})
    role, _ = DeviceRole.objects.get_or_create(slug="lab-core", defaults={"name": "Lab Core"})
    manufacturer, _ = Manufacturer.objects.get_or_create(slug="juniper", defaults={"name": "Juniper"})
    device_type, _ = DeviceType.objects.get_or_create(
        manufacturer=manufacturer, slug="junos-lab-router", defaults={"model": "Junos Lab Router"}
    )
    tag, _ = Tag.objects.get_or_create(
        slug="sr-mpls-lab-core", defaults={"name": "SR-MPLS Lab Core"}
    )

    for hostname in ("r1", "r2", "r3"):
        source = inventory_vars(f"host_vars/{hostname}.yml")
        device, _ = Device.objects.get_or_create(
            site=site,
            name=hostname,
            defaults={
                "device_type": device_type,
                "role": role,
                "status": "active",
            },
        )
        device.tags.add(tag)
        management, _ = Interface.objects.get_or_create(
            device=device, name="fxp0", defaults={"type": "virtual", "mgmt_only": True}
        )
        Interface.objects.get_or_create(
            device=device,
            name="ge-0/0/0",
            defaults={"type": "1000base-t", "description": "Data centre link"},
        )
        if device.primary_ip4_id is None:
            address = IPAddress.objects.create(
                address=f'{source["management_ipv4"]}/24',
                assigned_object=management,
                status="active",
            )
            device.primary_ip4 = address
            device.save(update_fields=["primary_ip4"])

    reader, created = User.objects.get_or_create(username="lab-inventory")
    if created:
        reader.set_unusable_password()
        reader.save(update_fields=["password"])

    permission, _ = ObjectPermission.objects.get_or_create(
        name="Lab inventory API views", defaults={"actions": ["view"]}
    )
    permission.users.add(reader)
    permission.object_types.set(
        ContentType.objects.filter(app_label__in=("dcim", "ipam", "extras", "tenancy", "virtualization"))
    )

    secret = os.environ["LAB_TOKEN_SECRET"]
    token = Token.objects.filter(
        user=reader, description="Ansible lab inventory", version=2, enabled=True
    ).first()
    if token is None:
        token = Token(user=reader, description="Ansible lab inventory", version=2, write_enabled=False)
        token.token = secret
        token.save()
    if not token.validate(secret) or token.write_enabled:
        raise ValueError("The demo inventory token no longer matches the local setup.")

    return token.get_auth_header_prefix().split()[1] + secret


print("LAB_INVENTORY_TOKEN=" + seed())
