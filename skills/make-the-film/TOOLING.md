# Tooling: facts about means

Reached from `SKILL.md` when you can name what you need. Everything here is about how to make a part, and none of it is a reason to change what the film is.

## Hardware and cloud GPUs

A strong local or cloud GPU (such as a Linux NVIDIA L4, A100, H100, or workstation GPU) makes a large practical difference — not just on the final render, but because fast frame times buy more passes in step 4. Shaders, signed-distance-field geometry, volumetric fur or clouds, fluid simulations, and multi-sample motion blur run orders of magnitude faster on GPU than CPU. If you are on a CPU-only machine and cannot move to a GPU box, pick lighter 2D, vector, or pixel renderers that still let you iterate quickly rather than spending the run on one slow pass.

## Bringing in a heavier means

1. **See what really runs.** A headless graphics context often opens on a software renderer even when a GPU is installed. Print the renderer or device string before you trust a speed.
2. **Proof one shot.** Render only the moment you need, from the same timing as the workprint, and put it beside the workprint frame at the same time. Keep the new route if it answers your question.
3. **Cost it.** Time a short stretch that includes the part's most expensive frames, scale it to the frames the part needs, and allow for other jobs on the machine. If the full route cannot finish, use a cheaper setting of it, or keep the workprint's route for that part.
4. **Look at the seams.** Two renderers in one film differ in scale, edges and colour. Look at the frames on both sides of every place the route changes.
5. **Conform and check again.** Swap the part into the cut, then repeat the delivery checks on the delivered file.

## Delivery verification

Run checks against the encoded file that will actually be handed over, not only its source frames or WAV.

1. **Inspect streams and duration.** Run `ffprobe -v error -show_streams -show_format -of json film.mp4`. Confirm a video stream exists. Record the measured container duration and compare it with the brief's target using an explicit tolerance. If the brief gives no tolerance, choose and report a sensible one before judging the result; do not silently round a mismatch away.
2. **Decode video.** Run `ffmpeg -v error -xerror -i film.mp4 -map 0:v:0 -f null -`. This check must not require audio, so intentionally silent films can pass.
3. **Decode audio when present.** First inspect the streams. If an audio stream exists, run `ffmpeg -v error -xerror -i film.mp4 -map 0:a:0 -f null -`. If no audio stream exists, confirm that silence is intentional; otherwise fail the delivery check.
4. **Check stream timing.** Compare the audio and video `start_time` values reported by ffprobe and investigate unexpected offsets. This is a coarse stream-start check, not proof that individual sound cues match picture events. Also compare known cue times against the corresponding picture events.
5. **Measure encoded sound.** Run `ffmpeg -hide_banner -nostats -i film.mp4 -map 0:a:0 -af ebur128=peak=true -f null -` when audio exists. Record integrated loudness and true peak and compare them with the delivery target. AAC can peak higher than its source WAV, so measure the encoded file.
6. **Inspect decoded images.** Review decoded frames from the final file at the first and last frames, both sides of every join, fast-motion passages and small readable details. Contact sheets are an overview, not a substitute for full-size inspection of suspect moments.

Report the target and measured duration, tolerance, whether audio was expected and present, the stream-start offset, loudness/true peak when measurable, and any checks not performed. Do not claim that measurements establish subjective balance or impact when you could not listen.

## Hardware-independent smoke test

The repository includes a small CPU-only FFmpeg smoke test at `tests/render_smoke.py`. It creates short synthetic clips with and without audio, probes their streams and duration, and decodes the resulting files. It is a CI sanity check for the media toolchain, not an artistic-quality test or a substitute for checking a real film's cue timing.

## Tested facts

Measured on headless Linux NVIDIA machines. Where the person has given you facts about the machine you are on, use those as the newer source.

- **GPU for headless OpenGL.** On headless Linux NVIDIA containers, the default EGL context can fall back to the CPU renderer (`llvmpipe`) even when `nvidia-smi` shows the GPU. Write a vendor file containing `{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}`, then set `__EGL_VENDOR_LIBRARY_FILENAMES` to that file's absolute path and prepend the NVIDIA library directory to `LD_LIBRARY_PATH` (`/usr/lib64-nvidia` on Google Colab). One reference 1080p scene took 0.39 ms a frame on the GPU and 66 ms on the CPU renderer.
- **Encoded sound peaks higher than its source.** A film's AAC track can exceed the peak of the WAV it came from. Measure the delivered file.
- **A sharp still hides motion faults.** Doubled edges from too few shutter samples show only in fast motion at delivery size.
- **A shader input that is declared and never read can be compiled away.** Binding it by name then fails. Read it in the shader.

## Tested commands

- Frames to a film: pipe raw RGB frames into `ffmpeg` (use `h264_nvenc` on GPUs with NVENC such as T4, L4, or G4 RTX PRO 6000, and `libx264` on CPU or compute-only GPUs such as A100 or H100) and set the colour tags.
- Describe a file: `ffprobe -v error -show_streams -show_format film.mp4`
- Video decode check (works for silent and sound films): `ffmpeg -v error -xerror -i film.mp4 -map 0:v:0 -f null -`
- Audio decode check (only when an audio stream exists): `ffmpeg -v error -xerror -i film.mp4 -map 0:a:0 -f null -`
- Loudness and true peak (only when an audio stream exists): `ffmpeg -hide_banner -nostats -i film.mp4 -map 0:a:0 -af ebur128=peak=true -f null -`
- Paginated sheets across a full clip (30 tiles per sheet at 2 fps): `ffmpeg -i film.mp4 -vf "fps=2,scale=480:-1,tile=6x5" sheet-%03d.png`

## Sound you cannot hear

Most agents cannot play audio back to themselves. Measure levels on the delivered sound and compare its cue times with the picture's events. That shows the cues land and the levels are safe. It cannot tell you whether an impact feels right or one sound masks another, so report balance and feel as unheard.
