# PipeWire stub units — why they exist

`arduino-app-cli daemon` (0.14.x, `internal/orchestrator/pipewire/pipewire.go`) runs
`systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber.service` before every
app start and retries **30 times at 500 ms** on *any* error, "Unit not found" included, then
carries on. The UNO Q image has no PipeWire, so every boot and every `app start` pays ~15 s for
nothing (MEASURED 2026-11-18/19, RESULTS). These four user units make that command succeed at
once without installing PipeWire: two sockets listening on throw-away paths, a service that
never runs (socket-activated only) and a one-shot that is `true`. Nothing else on the image
asks for these units. Installed into `~/.config/systemd/user/` by `install.sh`; remove the four
files + `systemctl --user daemon-reload` to undo. If real PipeWire is ever installed, delete them
first — the package's units would be shadowed by these.
