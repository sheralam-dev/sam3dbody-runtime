param([ValidateSet('cpu','cuda')][string]$Backend='cpu')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Set-Location (Split-Path $PSScriptRoot)
python runtime/test_adapter.py
New-Item -ItemType Directory -Force dependencies,dist | Out-Null
if (!(Test-Path dependencies/opencv/build/OpenCVConfig.cmake)) {
    Invoke-WebRequest 'https://github.com/opencv/opencv/releases/download/4.11.0/opencv-4.11.0-windows.exe' -OutFile dependencies/opencv.exe
    & 7z x dependencies/opencv.exe '-odependencies' -y | Out-Null
}
$build="build-$Backend"
$gpu=if($Backend -eq 'cuda'){'ON'}else{'OFF'}
cmake -S . -B $build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl "-DOpenCV_DIR=$PWD/dependencies/opencv/build" -DCMAKE_DISABLE_FIND_PACKAGE_CUDAToolkit=ON -DSAM3D_TENSORRT=OFF "-DSAM3D_ORT_CUDA=$gpu" -DGGML_NATIVE=OFF -DBUILD_SHARED_LIBS=ON
cmake --build $build --target fast_sam_3dbody_run offline_sam_3dbody_render core_test calib_test --parallel 4
$stage="$PWD/$build/package"
New-Item -ItemType Directory -Force "$stage/bin","$stage/bvh","$stage/onnx","$stage/licenses","$stage/include" | Out-Null
Copy-Item "$build/*.exe","$build/*.dll" "$stage/bin"
Copy-Item "$build/src/multiview/calib_test.exe" "$stage/bin"
Copy-Item "$build/bin/*.dll" "$stage/bin"
Get-ChildItem "$build/_deps" -Recurse -Filter *.dll | Copy-Item -Destination "$stage/bin"
Copy-Item "$build/onnxruntime_dl/lib/*.dll" "$stage/bin"
Copy-Item dependencies/opencv/build/x64/vc16/bin/opencv_world4110.dll,dependencies/opencv/build/x64/vc16/bin/opencv_videoio_ffmpeg4110_64.dll "$stage/bin"
# App-local MSVC runtime: users need no compiler or Visual Studio install.
$crt=Get-ChildItem "$env:VCToolsRedistDir/x64" -Directory -Filter '*.CRT' | Select-Object -First 1
if (!$crt) { throw 'MSVC redistributable CRT directory not found' }
Copy-Item "$($crt.FullName)/*.dll" "$stage/bin"
Copy-Item bvh/*.bvh "$stage/bvh"
Copy-Item src/core/fast_sam_3dbody_capi.h "$stage/include"
Copy-Item LICENSE "$stage/licenses/SAM3DBody-MIT.txt"
Copy-Item "$build/onnxruntime_dl/LICENSE" "$stage/licenses/ONNX-Runtime.txt"
Copy-Item "$build/_deps/ggml-src/LICENSE" "$stage/licenses/ggml.txt"
Copy-Item "$build/_deps/miniz-src/LICENSE" "$stage/licenses/miniz.txt"
Copy-Item dependencies/opencv/LICENSE* "$stage/licenses"
Copy-Item runtime/fetch_models.py,runtime/capture.py,runtime/models.json "$stage"
Copy-Item RUNTIME.md "$stage/README.md"
@{backend=$Backend;platform='windows-x64';upstream='873367622bc37da3ad57371758401c9ce1010287';revision=(git rev-parse HEAD);onnxruntime='1.20.1';opencv='4.11.0';ggml='4b326040f9303c302abf1ab9703261be2286b167'} | ConvertTo-Json | Set-Content "$stage/runtime.json"
# Exercise DLL loading from the staged distribution with dependency build dirs absent from PATH.
$savedPath=$env:PATH
try {
    $env:PATH="$env:SystemRoot/system32;$env:SystemRoot"
    & "$stage/bin/core_test.exe"
    & "$stage/bin/calib_test.exe" "$PWD/src/multiview/test_data/sample.calib"
    # Upstream's offline --help returns 1; check output as well as that documented code.
    $PSNativeCommandUseErrorActionPreference=$false
    $help=& "$stage/bin/offline_sam_3dbody_render.exe" --help 2>&1 | Out-String
    if ($LASTEXITCODE -notin 0,1 -or $help -notmatch 'Usage:') { throw "Staged runtime failed (exit $LASTEXITCODE): $help" }
    $PSNativeCommandUseErrorActionPreference=$true
} finally { $env:PATH=$savedPath }
python runtime/test_runtime.py "$stage"
$archive="dist/sam3dbody-windows-x64-$Backend.zip"
Compress-Archive "$stage/*" $archive -Force
$hash=(Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
"$hash  $(Split-Path $archive -Leaf)" | Set-Content "$archive.sha256"
