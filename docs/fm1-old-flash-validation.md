# ReplicantFM1 2.1.0 on an FM-1 with the original flash chip

Hardware test by Rafael Rodriguez ([@rafabots](https://github.com/rafabots)), 2026-12-30.

## Test setup

| Item | Observed value |
| --- | --- |
| Device | M-VAVE FM-1 |
| Flash | Puya P25Q80H, JEDEC `0x856014`, 1 MiB |
| Previous application | M-VAVE stock 015 |
| Bootloader before and after installation | m-bootloader `3.1-f71b87f` (fm1) |
| Computer | MacBook Pro with Apple M2 Pro, arm64, macOS 26.5.2 |
| Flashing tool | [M-Flasher 0.13.0](https://github.com/tidelands/m-flasher/releases/tag/v0.13.0) |
| Firmware | [ReplicantFM1 2.1.0](https://github.com/DanimanX/ReplicantFM1/releases/tag/v2.1.0), identity `FM-1_9020100` |

The application was installed using M-Flasher's firmware operation in USB download mode. The Python MIDI installer was used for its read-only `--info` command after reboot. No update to stock 016 was needed.

## Reproduce the package check

Download the asset from the official release. The SHA-256 below is published in that release and was independently computed on the downloaded `.fwsc` file.

```sh
gh release download v2.1.0 --repo DanimanX/ReplicantFM1 \
  --pattern ReplicantFM1-2.1.0.fwsc --dir build/verify
shasum -a 256 build/verify/ReplicantFM1-2.1.0.fwsc
```

```text
7ea491f7ba408106060a5e4afa89c87b93fdfd0dbd22e46da8ce2ba922b67fee
```

The GitHub build attestation also verified successfully for the `v2.1.0` tag and commit `63f453f4d9df267d05c94a5f473ec0de85aea0f8`:

```sh
gh attestation verify build/verify/ReplicantFM1-2.1.0.fwsc \
  --repo DanimanX/ReplicantFM1 \
  --signer-workflow zvenson/fm1-build/.github/workflows/build.yml \
  --source-ref refs/tags/v2.1.0 \
  --source-digest 63f453f4d9df267d05c94a5f473ec0de85aea0f8
```

With SHA-256 preflight support in this branch, the same package can be checked without connecting a device or installing MIDI libraries:

```sh
python3 tools/fm1_install.py build/verify/ReplicantFM1-2.1.0.fwsc \
  --check-package --sha256 7ea491f7ba408106060a5e4afa89c87b93fdfd0dbd22e46da8ce2ba922b67fee
```

Expected output: `FM-1_9020100: SHA-256 verified (...)`.

For an offline negative test, copy the public package to a temporary file and flip one bit at file offset `0x2000`. The original installer accepted the altered file's identity and loader marker in `load_package()`. The SHA-256 preflight rejects that copy with exit status 2. Neither experiment sends MIDI or writes to a device. This demonstrates host-side detection of a changed download; it does not establish that the firmware's own checks would accept damaged data.

## Reproduce the hardware procedure

This describes the installation already performed. Use a direct USB data connection and keep the FM-1 powered during a write. The following commands assume a compatible FM-1 with m-bootloader already installed and M-Flasher 0.13.0 in Applications.

1. Enter USB download mode by holding REC while switching on the FM-1. Confirm that M-Flasher detects it with `find`. Read the model, flash chip and bootloader information.
2. Save a full flash backup with `backup`, keeping its `.bin` and matching `.json` together. Make a second independent read and compare both backups before proceeding.
3. Run the firmware action with the verified release package. Review the proposed sector range before answering `yes`. M-Flasher saves a separate recovery backup before erasing sectors. The firmware action retains the existing boot area.
4. After write verification, make another full backup before the first application boot. Compare it with the pre-write backup. Then restart and verify the installed identity via MIDI.

```sh
MF=/Applications/M-Flasher.app/Contents/MacOS/M-Flasher
"$MF" find
"$MF" backup ./build/device-backups
"$MF" backup ./build/device-backups
"$MF" firmware build/verify/ReplicantFM1-2.1.0.fwsc \
  --backup-dir ./build/device-backups
"$MF" backup ./build/device-backups
"$MF" restart
python3 tools/fm1_install.py --info --port 'X0X FM-1'
```

The `--info` command needs Python 3, `mido` and `python-rtmidi`. To recover the previous application and its saved data, enter download mode and use M-Flasher's restore action with the full verified pre-installation backup and `--keep-bootloader`. Keep those files locally; a full image contains device-specific data and may include stock firmware.

### Local verification of the flash images

Replace `before.bin` and `after.bin` with the two actual filenames (one before the installation, one immediately after writing and before reboot). The script reads the files and checks their accompanying metadata without emitting any unit identifiers.

```sh
python3 - before.bin after.bin <<'PY'
import hashlib, json, sys
from pathlib import Path

def verified(path):
    p = Path(path)
    data = p.read_bytes()
    metadata = json.loads(p.with_suffix('.json').read_text())
    assert len(data) == 0x100000
    assert hashlib.sha256(data).hexdigest() == metadata['sha256']
    return data

before, after = map(verified, sys.argv[1:])
changed = [offset for offset in range(0, len(before), 0x1000)
           if before[offset:offset + 0x1000] != after[offset:offset + 0x1000]]
assert before[:0x4000] == after[:0x4000]
assert before[0x93000:] == after[0x93000:]
print(len(changed), 'sectors changed')
print('Boot area and all data after the application are identical')
PY
```

## Observed results

| Verification | Result on this unit |
| --- | --- |
| Original and subsequent backups | Each image was 1,048,576 bytes; all SHA-256 values matched the associated JSON metadata |
| Independent backups after m-bootloader installation | Two full reads had identical SHA-256 values; the automatic pre-write backup matched them byte for byte |
| Planned write | 143 sectors of 4 KiB (`0x04000`–`0x92FFF`), 572 KiB |
| Write verification | M-Flasher reported that the chip's CRC32 matched the written content |
| Independent post-write read | Full-flash CRC32 matched; the image matched the expected merge of the old flash and the package's application bytes |
| Bootloader and factory data | The first 16 KiB and all bytes at `0x93000`–`0xFFFFF` were unchanged before first boot |
| Application | `OK`, version `X0X 2.1.0 BETA` in M-Flasher, consistent with the release build script's version string |
| Reboot and USB MIDI | Successful restart; MIDI port `X0X FM-1`, `--info` returned `FM-1_9020100 [running]` |
| USB audio enumeration | macOS recognized a stereo USB audio input, 44.1 kHz |

The firmware package's public checksum is included above. The unit-specific full flash hashes, flash dumps and metadata are kept locally. The device was later used with another firmware; no flash operation was performed for the new CLI preflight tests.

### Tests still pending on physical hardware

- Audition audio from the internal speaker, line output and USB audio stream.
- Check transport and timing against a DAW's incoming MIDI clock.
- Save a pattern, power-cycle and confirm persistence.
- Perform a full rollback and confirm that the old application and saved project return. The backup files and their checksums were verified; recovery was not exercised as part of this Replicant installation.

These results cover one older-flash device and one release. They are not measurements of audio quality or evidence of compatibility with all hardware revisions.

## Host tests of the CLI change

I ran these tests on the Mac without the hardware connected. The package used by the OTA and Python/JavaScript comparison tests was a copy of the verified release asset.

| Test | Result |
| --- | --- |
| `python3 tests/install_test.py` | Pass, including the five new SHA-256 tests and comparison with `web/fm1pkg.js` |
| `node tests/host/installer_hs_test.mjs` | Pass |
| `tests/ota_test.c` (compiled on host) | Pass with the release `.fwsc` |
| `tests/host/flash_ok_test.c` (compiled on host) | Pass |
| `tests/storage_test.c` (compiled on host) | Pass |
| `tests/backup_test.c` and `tests/x0x_backup_test.py` | Pass with simulated flash and MIDI |

The full firmware build and the full DSP test suite were not run for this host-only change.
