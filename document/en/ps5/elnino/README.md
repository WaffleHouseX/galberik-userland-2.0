# ElNino

A PS5 WebKit jailbreak chain for firmware **14.42**, **14.40**, **14.23**,
**14.22**, **14.20**, **14.10** and **14.00**, by **BreadJS**, **Ascend** &
**GK1899**.

Open the page in the PS5 browser and the chain runs automatically. All output
shows live in the on-screen **Logs** panel.

## How to use

This fork is self-hosted. Do not use the public DNS server or the GitHub Pages
link from the original ElNino project. Run the kit from a PC on the same
network as the PS5:

1. On the PC, run `python host.py --ip PC-LAN-IP` from the repository root.
2. On the PS5, set the network DNS primary to the PC IP and the secondary to
   `0.0.0.0`.
3. Do a full Restart PS5, then open the User's Guide one time.
4. Wait for "Jailbreak complete!". The PC host then sends kstuff,
   ShadowMountPlus, nexHEN and Payload Manager to the PS5 loader.

See the root `README.md` for full steps and troubleshooting.

## Supported firmware

| Firmware | Status |
| :------: | :----- |
| 14.42    | Supported; tested on device |
| 14.40    | Supported |
| 14.23    | Supported |
| 14.22    | Supported |
| 14.20    | Supported |
| 14.10    | Supported |
| 14.00    | Supported |

## Credits

- **BreadJS**, **Ascend** & **GK1899** — authors of the original ElNino jailbreak
  that this 14.42 port is based on
- **GhostWaddles** — 14.42 jailbreak port and fd-table reclaim fix, automatic
  payload loading, and the self-host kit and GitHub repository
- **Mykhal**, **Xae**, **Fat**, **Tuffer**, **TheRealDavid**, **RMiHARG**,
  **Penny**, **Drastic** — helped make the payloads work on firmware 14.42 and
  tested them
- **SSN (Jaden Miller)** — gave us userland R/W
- **TFujiwara** — gave NaN subscription for GLM 5.3
- **discodrew** — for using Claude subscription
- **UnknownLabs community** — thanks for the ride and the fun calls

## PR Credits

- **n13ldo** — small fixes for 14.00 support
