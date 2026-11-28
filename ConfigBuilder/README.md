# Run the Junos SR-MPLS lab

Use three Junos instances with support for OSPF SR-MPLS, TI-LFA and MPLS L3VPN. Give each router a management interface and wire the data ports below. The inventory uses documentation addresses on data links and private addresses on loopbacks and management. The simulated peers need their own config.

| Link | Side A | Side B | IPv4 subnet |
| --- | --- | --- | --- |
| R1–R2 | R1 `ge-0/0/2.0` | R2 `ge-0/0/1.0` | `192.0.2.4/31` |
| R1–R3 | R1 `ge-0/0/1.0` | R3 `ge-0/0/1.0` | `192.0.2.6/31` |
| R2–R3 | R2 `ge-0/0/2.0` | R3 `ge-0/0/2.0` | `192.0.2.8/31` |
| ISP A | R1 `ge-0/0/3.0` | Simulated transit AS 64530 | `192.0.2.2/31` |
| ISP B | R2 `ge-0/0/3.0` | Simulated transit AS 64531 | `192.0.2.0/31` |
| Data centres | Each PE `ge-0/0/0.1` | Its site router, VLAN 1 | See `host_vars/` |

Configure the two upstream peers to advertise IPv4 and IPv6 defaults. Configure the data-centre routers as eBGP peers on VLAN 1 using the peer addresses and ASNs in the inventory. The R3 site router must be able to forward traffic to the two example service prefixes. The service routes illustrate advertisement and failover. Host and NAT configuration are outside this lab.

## Generate locally

From this directory, use Python 3.12 or newer.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
ansible-playbook -i inventory/CORE/hosts.core.yml generate.yml
```

The three configurations appear under `build/`. Rendering requires no router access.

To discover the routers and read configuration variables from NetBox, use the [NetBox inventory demo](../netbox/README.md).

## Check and deploy

Bootstrap management reachability and enable NETCONF on each device. Create a non-root lab account with commit privileges and install its public key on each router. Make the private key available to your SSH agent, and verify each router's host key in your known-hosts file. Adjust the inventory management addresses and NETCONF port to match the lab.

```sh
ansible-galaxy collection install -r requirements.yml
ansible-playbook -i inventory/CORE/hosts.core.yml deploy.yml -e lab_ssh_user=lab-operator
```

Use dedicated lab routers. By default, the playbook loads the candidate to compare it with the active configuration and then discards it. For device-side validation, load the generated file in a private Junos configuration session, run `commit check`, and discard the candidate. Check for a pending confirmed commit first because `commit check` can confirm it. [Junos commit guide](https://www.juniper.net/documentation/us/en/software/junos/cli/topics/topic-map/junos-configuration-commit.html)

Add `--limit r1 -e lab_commit=true` to request a five-minute confirmed commit on R1 if the candidate has changes. Verify its configuration and management access, then issue `commit comment "Confirm SR-MPLS lab configuration"` on the router before the timer expires. Repeat for the other routers.

## Verify on the routers

```text
show ospf neighbor
show bfd session
show route table inet.3
show route table mpls.0
show bgp summary
show route table LAB-INTERNET.inet.0
show route table LAB-INTERNET.inet6.0
```

1. Check for two full OSPF neighbours on each PE, BFD sessions on the core links and both remote PE loopbacks in `inet.3`.
2. Confirm that R1 and R2 have the two R3 service routes in the VRF. Check that they advertise only those IPv4 service routes to their upstream peers.
3. During a continuous test flow between sites, take down the R1–R3 core link. Verify that traffic moves through R2 and measure the interruption. Restore the link.
4. Withdraw one ISP default while leaving the core intact. Confirm that a test flow from R3 moves to the remaining exit. Repeat for IPv6 if the test endpoints support it.
