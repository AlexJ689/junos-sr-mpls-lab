# Building a three-router SR-MPLS lab with Junos and Ansible

I built a small Junos lab to see how segment routing, fast reroute and an MPLS L3VPN fit together. Three routers are enough to give each core link an alternate path and to model two independent Internet exits.

![Three Junos routers in a triangle, with simulated ISP uplinks on R1 and R2 and one data-centre trunk on each router](assets/topology.png)

## The underlay and overlay

R1, R2 and R3 run point-to-point OSPF in area 0. Each router advertises its loopback and a unique node SID index from the shared segment routing global block. BFD helps detect a silent link failure, and TI-LFA can install a repair path before OSPF reconverges. The lab uses a 300 ms BFD interval and a multiplier of 3, giving a nominal detection time of about 900 ms at those negotiated timers. [Juniper OSPF TI-LFA guide](https://www.juniper.net/documentation/us/en/software/junos/ospf/topics/topic-map/configuring-ospf-routing-policy.html), [Juniper BFD guide](https://www.juniper.net/documentation/us/en/software/junos/ospf/topics/topic-map/configuring-ospf-fault-detection-using-bfd.html)

MP-BGP runs in a full mesh between the loopbacks and carries VPNv4 and VPNv6 routes. Each PE has its own route distinguisher and shares the route target for the `LAB-INTERNET` VRF. Each data-centre handoff uses a tagged VLAN with separate IPv4 and IPv6 eBGP sessions. [Juniper L3VPN guide](https://www.juniper.net/documentation/us/en/software/junos/vpn-l3/topics/concept/l3-vpns-overview.html)

R1 and R2 accept only default routes from their simulated ISPs. They advertise only the example DNS host route and HTTP subnet reached through R3. This gives the lab two distinct failures to test. A core link outage exercises TI-LFA. A withdrawn ISP default exercises BGP failover.

## Automating the configuration

Ansible reads the inventory and renders one Junos configuration per router. The same templates build the interfaces, OSPF, MP-BGP and the VRF on all three routers. Per-router YAML supplies addresses, peers and SID indexes. Rendering runs locally. Deployment uses NETCONF with a preconfigured SSH key and previews and discards the candidate by default.

The [lab guide](ConfigBuilder/README.md) includes the interface map, setup commands and a checklist for testing both failure cases. The configs were rendered locally for all three routers. Device-side validation and forwarding behaviour still need to be verified on a running Junos lab.

## Using NetBox as Ansible inventory

The [NetBox demo](netbox/README.md) runs locally in Docker Compose. Ansible discovers the three routers and reads their management IPs and interface descriptions from NetBox. After I edited the description of `ge-0/0/0` on R1 in NetBox, the next render produced this diff.

```diff
-        description "Data centre link";
+        description "R1 data-centre handoff";
```
