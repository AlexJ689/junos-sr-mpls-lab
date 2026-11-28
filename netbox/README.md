# NetBox inventory demo

Docker Compose runs NetBox, its worker, PostgreSQL and one Valkey instance with separate logical databases for queues and cache. The UI and API listen on `127.0.0.1:8000`. The setup seeds three synthetic Junos routers from the static inventory.

| NetBox field | Used by Ansible for |
| --- | --- |
| Device name and lab tag | Hosts `r1`, `r2`, `r3` in the `core` group |
| Primary IPv4 address | `ansible_host` and the management address in Junos |
| Interface description | The Junos `description` on the corresponding data-centre interface |

The Jinja templates, topology and peering settings are versioned in Git. The local generator can use either the static inventory or the NetBox inventory.

## Start the demo

Run from the repository root with Docker Compose running.

```sh
./netbox/setup.sh
```

Open [NetBox](http://127.0.0.1:8000) and sign in as `lab-admin`. The generated login password is the `SUPERUSER_PASSWORD` value in `netbox/.env`. Setup also saves a read-only API token to `netbox/.inventory-token`. Git ignores both files. Running setup again preserves edits to existing device and interface records.

## Show a NetBox change in Junos

From the repository root, use the Python environment from the [lab guide](../ConfigBuilder/README.md#generate-locally).

```sh
cd ConfigBuilder
. .venv/bin/activate
python -m pip install pytz
ansible-galaxy collection install -r ../netbox/requirements.yml
export NETBOX_TOKEN="$(cat ../netbox/.inventory-token)"
export ANSIBLE_INVENTORY_ANY_UNPARSED_IS_FAILED=true
ansible-inventory -i inventory/NETBOX/netbox_inventory.yml --playbook-dir . --graph
ansible-playbook -i inventory/NETBOX/netbox_inventory.yml generate.yml
cp build/r1.conf build/r1.before.conf
```

The inventory graph should list `r1`, `r2`, and `r3` under `core`.

In NetBox, open **Devices → r1 → Interfaces → ge-0/0/0** and edit its description to `R1 data-centre handoff` or another new value. Render again and compare the files.

```sh
ansible-playbook -i inventory/NETBOX/netbox_inventory.yml generate.yml
diff -u build/r1.before.conf build/r1.conf
```

The diff should show only R1’s interface description. This demo uses the local renderer and requires no router access.

To stop the stack while retaining its data, run `docker compose -f netbox/compose.yml stop` from the repository root.

[NetBox Docker](https://github.com/netbox-community/netbox-docker) · [Ansible inventory plugin](https://docs.ansible.com/projects/ansible/latest/collections/netbox/netbox/nb_inventory_inventory.html)
