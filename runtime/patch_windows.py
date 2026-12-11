"""One-time, checked source adaptation for the pinned upstream revision."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
def edit(name, old, new):
    p = root / name
    text = p.read_text(encoding="utf-8")
    assert old in text, (name, old[:80])
    p.write_text(text.replace(old, new), encoding="utf-8", newline="\n")

edit('CMakeLists.txt', 'GIT_TAG        master', 'GIT_TAG        4b326040f9303c302abf1ab9703261be2286b167')
edit('CMakeLists.txt', 'GIT_SHALLOW    TRUE\n    GIT_PROGRESS   TRUE\n)\nset(GGML', 'GIT_SHALLOW    FALSE\n    GIT_PROGRESS   TRUE\n)\nset(GGML')
edit('CMakeLists.txt', 'if(WITH_CUDA)\n                set(_ORT_SUFFIX', 'if(WITH_CUDA OR SAM3D_ORT_CUDA)\n                set(_ORT_SUFFIX')
edit('CMakeLists.txt', 'find_package(CUDAToolkit QUIET)', 'option(SAM3D_ORT_CUDA "Use prebuilt CUDA ONNX Runtime without compiling CUDA kernels" OFF)\nfind_package(CUDAToolkit QUIET)')
edit('CMakeLists.txt', '    set(ORT_LIBS onnxruntime::onnxruntime)\n    message', '''    if(WIN32)
        set_target_properties(onnxruntime::onnxruntime PROPERTIES
            IMPORTED_IMPLIB "${ORT_LIB}"
            IMPORTED_LOCATION "${ORT_LIB_DIR}/onnxruntime.dll")
    endif()
    set(ORT_LIBS onnxruntime::onnxruntime)
    message''')
edit('CMakeLists.txt', 'if(WIN32)\n    # M_PI', '''if(WIN32)
    set_target_properties(fast_sam_3dbody PROPERTIES WINDOWS_EXPORT_ALL_SYMBOLS ON)
    target_compile_definitions(fast_sam_3dbody PUBLIC NOMINMAX _CRT_SECURE_NO_WARNINGS)
    # M_PI''')
edit('CMakeLists.txt', '$<CXX_COMPILER_ID:GNU,Clang>', '$<AND:$<NOT:$<BOOL:${WIN32}>>,$<CXX_COMPILER_ID:GNU,Clang>>>')

name='src/core/fast_sam_3dbody.cpp'
edit(name, '#include "pthreadWorkerPool.h"', '#ifndef _WIN32\n#include "pthreadWorkerPool.h"\n#endif')
edit(name, 'struct workerPool         pipe_pool{};', '#ifndef _WIN32\n    struct workerPool         pipe_pool{};\n#endif')
edit(name, '        const int n = cfg.pipeline_depth;\n', '''#ifdef _WIN32
        if (cfg.pipeline_depth > 1)
            fprintf(stderr, "[FSB] Windows runtime processes frames sequentially.\\n");
        return false;
#else
        const int n = cfg.pipeline_depth;
''')
edit(name, '        return true;\n    }\n\n    void pipeline_stop()', '        return true;\n#endif\n    }\n\n    void pipeline_stop()')
for call in ['threadpoolDestroy(&pipe_pool);', 'threadpoolMainThreadPrepareWorkForWorkers(&pipe_pool);\n        threadpoolMainThreadKickWorkers(&pipe_pool);', 'threadpoolMainThreadWaitForKickedWorkersToFinishTimeoutSeconds(&pipe_pool, 0);']:
    edit(name, call, '#ifndef _WIN32\n        '+call+'\n#endif')
edit(name, '    static void* pipeline_worker(void* arg)', '#ifndef _WIN32\n    static void* pipeline_worker(void* arg)')
edit(name, '    // Called on a pool worker.', '#endif\n    // Called on a pool worker.')
edit(name, 'opts.EnableProfiling(prefix.c_str());', 'opts.EnableProfiling(std::filesystem::path(prefix).c_str());')
edit(name, 'std::make_unique<Ort::Session>(e, path.c_str(), opts)', 'std::make_unique<Ort::Session>(e, std::filesystem::path(path).c_str(), opts)')

name='src/core/cli_common.h'
edit(name, '#include <glob.h>', '#ifndef _WIN32\n#include <glob.h>')
edit(name, '#include "fast_sam_3dbody.h"', '#else\n#include <windows.h>\n#include <algorithm>\n#endif\n\n#include "fast_sam_3dbody.h"')
edit(name, 'ssize_t n = ::readlink("/proc/self/exe", buf, sizeof(buf) - 1);', '''#ifdef _WIN32
        auto n = GetModuleFileNameA(nullptr, buf, sizeof(buf) - 1);
        if (n >= sizeof(buf) - 1) n = 0;
        std::replace(buf, buf + n, '\\\\', '/');
#else
        ssize_t n = ::readlink("/proc/self/exe", buf, sizeof(buf) - 1);
#endif''')
edit(name, '            std::string pattern = c.onnx_dir + "/libreyolo*.onnx";', '''#ifdef _WIN32
            std::vector<std::string> matches;
            std::error_code ec;
            for (const auto& entry : std::filesystem::directory_iterator(c.onnx_dir, ec)) {
                const auto name = entry.path().filename().string();
                if (name.rfind("libreyolo", 0) == 0 && entry.path().extension() == ".onnx")
                    matches.push_back(entry.path().string());
            }
            std::sort(matches.begin(), matches.end());
            if (!matches.empty()) c.yolo_path = matches.front();
#else
            std::string pattern = c.onnx_dir + "/libreyolo*.onnx";''')
edit(name, '            globfree(&g);', '            globfree(&g);\n#endif')
