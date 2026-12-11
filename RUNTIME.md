# SAM3DBody runtime for Blender add-ons

Windows x64 runtime packaging of [AmmarkoV/SAM3DBody-cpp](https://github.com/AmmarkoV/SAM3DBody-cpp), pinned to `873367622bc37da3ad57371758401c9ce1010287`. Original source, MIT license and authorship are retained. See README.md in the source repository for upstream documentation.

## Install

Download a CPU or CUDA ZIP from this repository's Releases and extract it to a writable runtime folder. Each contains the native C API DLL, offline BVH exporter, required OpenCV/ONNX Runtime/ggml DLLs, skeleton templates and a standard-library-only Python adapter. Python is needed only for the convenience scripts; Blender's Python can run them. Native inference does not require PyTorch or a Python environment.

Model weights are separate downloads with their own upstream terms. Review the [model repository](https://huggingface.co/AmmarkoV/SAM3DBody-cpp-onnx-models) and underlying model licenses before using or distributing weights. No weights are included in Git or release ZIPs. The downloader verifies upstream file sizes and SHA-256 hashes; successful files are reused on retry.

```powershell
python fetch_models.py --backend cuda
python capture.py --video "D:/clips/input.mp4" --output "D:/capture/person.bvh"
```

For CPU use the CPU package and `--backend cpu` when downloading. CPU inference is slow for this large model. CUDA inference requires an NVIDIA driver, CUDA 12.x and cuDNN 9.x runtime DLLs on PATH. The CUDA package uses ONNX Runtime's GPU provider for the neural networks; ggml heads and LBS run on CPU. CUDA/cuDNN/driver installers are not bundled. TensorRT, the Linux viewer and concurrent frame pipelining are excluded from this Windows package.

Output is one BVH per tracked person, such as `person_0.bvh`. Import into Blender with the BVH importer, then retarget to your character; this runtime does not implement add-on rig retargeting. It is a separate backend from MoCapAnything and does not implement that add-on's existing worker protocol.

## Add-on integration

Import `capture.py` by path and call `command(video, output, models)` to get an argument list. Launch it with `subprocess.Popen`, `cwd=runtime_folder`, and `env=dict(os.environ, SAM3D_AUTO_FETCH='0')`; use a log file for stdout/stderr and poll from a Blender timer. Terminate the process to cancel. Avoid blocking Blender's UI thread. Keep DLLs in their own process rather than loading OpenCV into Blender. Model files are read from explicit absolute paths, so the add-on does not depend on Blender's working directory.

## Build and validation

GitHub Actions builds CPU and CUDA packages on Windows 2022 with clang-cl, Visual Studio's SDK, CMake and Ninja. Run `runtime/build.ps1 -Backend cpu` in an equivalent developer shell. Dependencies are ggml `4b326040f9303c302abf1ab9703261be2286b167`, miniz 3.0.2, OpenCV 4.11.0 and ONNX Runtime 1.20.1. `GGML_NATIVE=OFF` avoids compiling exclusively for the build runner's CPU. The build runs core/calibration tests, staged CLI startup and C API export checks without models. Tagged `v*` builds publish ZIPs and SHA-256 files only after both builds pass.

These checks do not validate model inference, GPU compatibility or motion quality. Those require separately downloaded models and an actual video/GPU trial. `runtime.json` records the source revision and backend. Windows source adaptations include DLL exports/imports, wide ONNX paths and replacements for Linux CLI path discovery. Windows processes frames sequentially.
