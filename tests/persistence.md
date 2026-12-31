# Persistence checks on a host

Run from the repository root with a C99 compiler. The simulator needs Pillow with
libraqm for the font generator. These checks use synthetic data and the public
format 1 fixture. They do not open MIDI ports or access a device.

```sh
set -e
mkdir -p build/host
for name in storage backup; do
    cc -std=c99 -Wall -Wextra -Werror -Wno-unused-function -O2 \
        -o build/host/${name}_test tests/${name}_test.c
    build/host/${name}_test
done
sh host/build_host.sh
for name in backup autosave tornsave migrate patterns savewait; do
    mkdir -p build/scenarios/$name
    build/host/x0x_host tests/scenarios/$name.x0x build/scenarios/$name
done
```

- The NOR model cuts a save after each prefix of the 32-byte header (1–31
  bytes). For these data the previous copy must still load. A real power
  loss may leave a different bit pattern.
- The restore test sends 16 short files with a valid transfer CRC for each
  prefix. A short file must leave the active set and calibration intact,
  without a prompt, reload or pending restore. Staging may change inactive
  sectors. A separate test cuts power during restore and checks the journal.
- The backup scenario restores an older project, edits its patterns, then
  waits for autosave. After reboot it checks the patterns, song and motion
  lane. A second autosave stops after one object write. The next boot must
  recover the first edit. Project format 1 and backup container version 1
  are separate fields. An unsupported container version must be refused.

These checks also run in `tests/run_tests.sh`. They do not measure flash
endurance or establish compatibility with every firmware release.
