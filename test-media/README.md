# Synthetic media only

Run `python3 scripts/generate_media.py` from the repository root. Python uses only its standard library. FFmpeg needs librsvg, PNG/JPEG, libx264 and AAC. No download or input media is involved.

The generator stages original SVG layers, moves them with FFmpeg, adds a quiet pulsing tone and extracts a midpoint still. It checks each MP4 with FFprobe and decodes all streams with FFmpeg before replacing the generated pairs. Allow about 2 MB plus temporary files. Re-running replaces only bay and night MP4/JPEG outputs under `tv-app/assets/generated/`. That ignored location keeps literal Metro asset references within the app root and avoids a fixture server.

| Title | File stem | Motion and sound |
|---|---|---|
| Sunset Sail | bay | Boat moves right, 523 Hz pulse |
| Moonlight Express | night | Train moves right, 392 Hz pulse |

Both are 18 seconds at 960×540, 24 fps, H.264 yuv420p with AAC at 48 kHz. At +5 seconds the subject should be about 175 pixels farther right. Fixtures are deterministic in content. Encoder versions may change bytes. Future server integration will need five shows of ten ordered episodes and separate invalid fixtures. No household files belong here.
