<p align="center">
  <img src="assets/banner.png" alt="PS5 14.42 Jailbreak" width="100%">
</p>

# PS5 14.42 Jailbreak — self-host kit

Run the ElNino jailbreak chain from your own PC and load these payloads on the
PS5 automatically after the jailbreak:

| Payload | Version | File |
|---|---|---|
| kstuff (FPKG patches) | ElKerninoStuff 0.1.3 | `kstuff.elf` |
| ShadowMountPlus | 1.7beta14a | `shadowmountplus.elf` |
| nexHEN | v1.50 | `nexHEN-PS5.elf` |
| Payload Manager | v0.6.6 | `pldmgr_v0.6.6.elf` |

The kit is one Python file (`host.py`) with no third-party Python packages.
It starts three services on your PC:

- **DNS (port 53):** sends only `manuals.playstation` to your PC. All other
  sites go to the normal DNS server.
- **HTTPS page (port 443):** serves the ElNino page to the PS5 User's Guide.
- **Payloads (port 8080):** serves the four payload files.

When the page shows "Jailbreak complete!", `host.py` sends the payloads to the
PS5 loader (port 9021) in order: kstuff, ShadowMountPlus, nexHEN, Payload
Manager. The browser page does not send them, so a hung browser request cannot
block the loader.

**This is not permanent.** Run it again after each reboot. **Do not update the
PS5 firmware.**

## Fork it and host it for other people

The server must run on a PC in the same local network as the PS5. GitHub Pages
cannot do this because DNS on port 53 and the payload send to PS5 port 9021
need a PC. So each user clones your fork and runs `host.py` on their own PC.

1. Fork this repository on GitHub.
2. Tell this folder to use your fork, and push your commit:

   ```sh
   git remote set-url origin https://github.com/YOUR-NAME/galberik-userland-2.0.git
   git push origin main
   ```

   If `git push` says the repository is shallow, run `git fetch --unshallow`
   first. You can also create an empty repository on GitHub, add it as a
   remote, and push. The repository is about 14 MB because it includes the
   payload files.

3. Optional: on GitHub, open **Releases → Draft a new release**, tag it, and
   attach `ps5-1442-jailbreak.zip` (the same kit in a zip file). Then people
   can download it without git.

Other people use your fork like this:

```sh
git clone https://github.com/YOUR-NAME/galberik-userland-2.0.git
cd galberik-userland-2.0
python host.py --ip YOUR-PC-IP
```

## Quick start (PC)

Requirements: Windows or Linux PC on the same LAN as the PS5, Python 3, and a
network connection from the PS5 to the PC. Allow Python through the PC
firewall.

```sh
python host.py --ip <PC-LAN-IP>
```

- On Linux and macOS use `python3` and `sudo` (ports 53 and 443 need it).
- If you omit `--ip`, `host.py` uses the default-route address. Pass `--ip`
  when you use a VPN or have more than one network adapter.
- Keep the terminal open. Wait for these lines:

  ```text
  >> FakeDNS is listening on 0.0.0.0:53
  [LOG] serving[PC-LAN-IP]:443
  [LOG] payloads on http://PC-LAN-IP:8080
  ```

- Options: `--port`, `--dns-port`, `--payload-port`, `--no-dns`.

## Quick start (PS5)

1. Settings → Network → Set Up Internet Connection → Advanced → DNS:
   - Primary DNS: your PC IP
   - Secondary DNS: `0.0.0.0`
2. Do a full **Restart PS5**.
3. Open **Settings → User's Guide** one time. Accept the certificate prompt
   the first time.
4. Wait. The page shows the log steps and then **"Jailbreak complete!"**.
   Then the payloads load one by one. Wait about 10 seconds after kstuff.
5. Look for the PS5 notifications: first the kstuff (FPKG patch) notification,
   then the nexHEN notification.
6. Use the result:
   - nexHEN Toolbox: Settings → nexHEN Toolbox
   - Payload Manager: `http://PS5-IP:8084`
   - ShadowMountPlus page: `http://PS5-IP:10101`

## If a payload does not start

Look at the terminal where `host.py` runs. The lines with `[PAYLOAD]` show each
step:

```text
[PAYLOAD] jailbreak done from 192.168.1.50; sending payloads from 192.168.1.10:8080
[PAYLOAD] waiting for elfldr on 192.168.1.50:9021
[PAYLOAD] kstuff.elf -> HTTP/1.1 200 OK
```

- `elfldr ... not reachable`: the loader did not start, or the PC firewall
  blocks port 9021 on the PS5. Check the page log for the verdict line.
- `[LOG] GET /kstuff.elf 200` on port 8080: the PS5 loader fetched the file.
- Do a full Restart PS5 and try again after a failed run. One page load per
  boot. Keep the page open while the payloads load.
- The PS5 must not be on a newer firmware. Payloads that do not list 14.42 in
  their own release notes will not work.

## Updating payloads

Put new ELF files in `document/en/ps5/elnino/payloads/`. Keep the file names,
or change `PAYLOAD_NAMES` in `host.py`. `PAYLOAD_WAIT_AFTER` sets the wait
time for each payload.

Current payload sources:

- kstuff: <https://github.com/Fenix46/kstuff-ng-14.23/releases/tag/v0.1.3>
- ShadowMountPlus: <https://github.com/drakmor/ShadowMountPlus/releases/tag/1.7beta14a>
- nexHEN: <https://github.com/ItsJokerZz/nexHEN/releases/tag/v1.50>
- Payload Manager (pldmgr): <https://github.com/itsPLK/ps5-payload-manager/releases/tag/v0.6.6>

The payloads are third-party files. Check each project's release notes for
firmware support and its own license before you update.

## Firmware support

| Firmware | ElNino chain | Notes |
|---|---|---|
| 13.60 – 14.23 | supported | Original ElNino profiles |
| 14.40 | supported | Offsets shared with 14.42 |
| 14.42 | tested on device | Offsets ported; payloads below tested |

Payloads in this kit support firmware 14.00 – 14.42. Firmware versions above
14.42 are not supported.

## Repository layout

```text
host.py                                   HTTPS host, DNS launcher, payload sender
scripts/fakedns.py                        fake DNS server (only manuals.playstation)
certs/localhost.pem                       self-signed TLS certificate and key
assets/banner.png                         banner image
document/en/ps5/index.html                entry page (redirects to ElNino)
document/en/ps5/elnino/
  index.html                              User's Guide entry page (ElNino)
  elfldr.elf                              payload loader for the PS5
  payloads/                               kstuff, ShadowMountPlus, nexHEN, pldmgr
  src/main.js                             script loader and post-jailbreak message
  src/core.js                             logger and beacons
  src/firmware/                           offsets and calibration, 14.00 – 14.42
  src/native/boot.fast.js                 14.42 kernel chain with fd-table reclaim fix
  src/native/                             ROP, call helpers, arena
  src/userland.js, src/webkit/            userland R/W and FontRanges entry
  README.md                               ElNino notes and credits
document/en/ps5/src/                      original Galberik 2.0 userland chain (not the default page)
README.md
LICENSE
```

## Credits

**14.42 jailbreak and self-host kit**

- **GhostWaddles** — got the jailbreak working on firmware 14.42 (offset port,
  fd-table reclaim fix), added automatic payload loading from the PC host, and
  made this self-host kit and GitHub repository.
- **Mykhal**, **Xae**, **Fat**, **Tuffer**, **TheRealDavid**, **RMiHARG**,
  **Penny**, **Drastic** — helped make the payloads work on firmware 14.42 and
  tested them.

**Based on**

- **BreadJS**, with **Ascend** and **GK1899** — made the original ElNino
  jailbreak that this 14.42 port is based on.
- [Andrew-dll](https://github.com/Andrew-dll/galberik-userland-2.0) — Galberik
  Userland 2.0, the base HTTPS and DNS host and the original userland chain.

**Payload authors**

- **Fenix46** — kstuff-ng 14.23 fork (kstuff)
- **drakmor** — ShadowMountPlus
- **ItsJokerZz** — nexHEN
- **PLK** — Payload Manager (pldmgr)

**ElNino credits**

- **SSN (Jaden Miller)** — gave userland R/W
- **TFujiwara** — gave NaN subscription for GLM 5.3
- **discodrew** — used Claude subscription
- **UnknownLabs community** — thanks for the ride and the fun calls

See `document/en/ps5/elnino/README.md` for more ElNino credits.

## License

This project is MIT licensed. See [LICENSE](LICENSE). The third-party ELF
payloads keep their own licenses.

## Security and legal

This is research code for hardware you own and are authorised to test. No
Sony firmware, keys or dumps are included. `certs/localhost.pem` is a
self-signed development certificate with its private key; it is committed so a
fresh clone can serve HTTPS at once. Regenerate it if you deploy the host
elsewhere.

Do not use this on hardware you do not own.
