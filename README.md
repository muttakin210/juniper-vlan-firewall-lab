# Juniper VLAN firewall lab

Four office VLANs (Admin, Staff, Server, Guest) kept apart by a Juniper SRX
firewall, built on one Windows 11 Pro laptop with Hyper-V.

```
Internet
   |
SRX-FW   vSRX: router, firewall, gateway of every VLAN
   |     one trunk: VLAN 10, 20, 30, 40
Switch   Hyper-V virtual switch (access and trunk ports)
   |        |        |        |
Admin 10  Staff 20  Server 30  Guest 40
```

| From | Server web | Server SSH | Other VLANs | Internet |
|---|---|---|---|---|
| Admin | allow | allow | allow | allow |
| Staff | allow | block | block | allow |
| Server | - | - | block | DNS, web and time only |
| Guest | block | block | block | allow, but no private addresses |

## Start here

Open `index.html` in a browser. It is a step-by-step guide in Bangla with:

- **Animated labs** that need no installation: a packet crossing VLANs, a port
  scan with and without protection, and DHCP. Allow and block results are read
  from the firewall policies in the guide.
- **Ten build steps** with commands to copy, from turning on Hyper-V to the
  final report.

## What you need

- Windows 11 Pro with about 5 GB of free RAM (9 GB with the optional second router)
- The Juniper vSRX 3.0 image for Hyper-V (`.vhd`) from
  [support.juniper.net](https://support.juniper.net/support/downloads/?p=vsrx3).
  It needs a Juniper account and is not included here.
- [Alpine Linux](https://alpinelinux.org/downloads/), Virtual x86_64, for the two test machines

## Configs

| File | For |
|---|---|
| `configs/1-SRX-FW.txt` | The firewall |
| `configs/2-R1-router.txt` | Optional edge router with OSPF |
| `configs/3-SRX-FW-after-R1.txt` | Changes to the firewall once R1 is added |
| `configs/4-EX-switch-report-only.txt` | Matching Juniper EX switch config, for the report |

Load one with `configure`, then `load set terminal`, paste, and press Ctrl+D.

Check that the files still agree with each other after an edit:

```
python tests/check_configs.py
```

## Status

The configs pass the offline checks above but have **not yet been run on a
vSRX**. Juniper lists Windows Server 2016 to 2022 as Hyper-V hosts, not
Windows 11. The guide has a fallback in case the VLAN trunk does not work.

The switch in this lab is Hyper-V, not Juniper: Juniper's virtual switch does
not run inside a virtual machine.
