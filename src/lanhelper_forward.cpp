// The exports of avifil32.dll, for lanhelper.cpp: each function looks up the system's on its first call and goes on to
// it, so nothing is loaded under the loader lock. lanhelper.def gives them their names.
#include <windows.h>

#include <string>

#define FORWARDS(X) \
    X(0, AVIBuildFilter) X(1, AVIBuildFilterA) X(2, AVIBuildFilterW) \
    X(3, AVIClearClipboard) X(4, AVIFileAddRef) X(5, AVIFileCreateStream) \
    X(6, AVIFileCreateStreamA) X(7, AVIFileCreateStreamW) X(8, AVIFileEndRecord) \
    X(9, AVIFileExit) X(10, AVIFileGetStream) X(11, AVIFileInfo) \
    X(12, AVIFileInfoA) X(13, AVIFileInfoW) X(14, AVIFileInit) \
    X(15, AVIFileOpen) X(16, AVIFileOpenA) X(17, AVIFileOpenW) \
    X(18, AVIFileReadData) X(19, AVIFileRelease) X(20, AVIFileWriteData) \
    X(21, AVIGetFromClipboard) X(22, AVIMakeCompressedStream) X(23, AVIMakeFileFromStreams) \
    X(24, AVIMakeStreamFromClipboard) X(25, AVIPutFileOnClipboard) X(26, AVISave) \
    X(27, AVISaveA) X(28, AVISaveOptions) X(29, AVISaveOptionsFree) \
    X(30, AVISaveV) X(31, AVISaveVA) X(32, AVISaveVW) \
    X(33, AVISaveW) X(34, AVIStreamAddRef) X(35, AVIStreamBeginStreaming) \
    X(36, AVIStreamCreate) X(37, AVIStreamEndStreaming) X(38, AVIStreamFindSample) \
    X(39, AVIStreamGetFrame) X(40, AVIStreamGetFrameClose) X(41, AVIStreamGetFrameOpen) \
    X(42, AVIStreamInfo) X(43, AVIStreamInfoA) X(44, AVIStreamInfoW) \
    X(45, AVIStreamLength) X(46, AVIStreamOpenFromFile) X(47, AVIStreamOpenFromFileA) \
    X(48, AVIStreamOpenFromFileW) X(49, AVIStreamRead) X(50, AVIStreamReadData) \
    X(51, AVIStreamReadFormat) X(52, AVIStreamRelease) X(53, AVIStreamSampleToTime) \
    X(54, AVIStreamSetFormat) X(55, AVIStreamStart) X(56, AVIStreamTimeToSample) \
    X(57, AVIStreamWrite) X(58, AVIStreamWriteData) X(59, CreateEditableStream) \
    X(60, DllCanUnloadNow) X(61, DllGetClassObject) X(62, EditStreamClone) \
    X(63, EditStreamCopy) X(64, EditStreamCut) X(65, EditStreamPaste) \
    X(66, EditStreamSetInfo) X(67, EditStreamSetInfoA) X(68, EditStreamSetInfoW) \
    X(69, EditStreamSetName) X(70, EditStreamSetNameA) X(71, EditStreamSetNameW)

namespace {

constexpr const char* kNames[] = {
#define NAME(index, name) #name,
    FORWARDS(NAME)
#undef NAME
};

FARPROC g_functions[sizeof(kNames) / sizeof(kNames[0])] = {};

}  // namespace

// By full path: this file is the avifil32.dll a plain name would find.
extern "C" FARPROC __stdcall LanHelperForward(int index) {
  if (g_functions[index] == nullptr) {
    wchar_t folder[MAX_PATH];
    const UINT length = GetSystemDirectoryW(folder, MAX_PATH);
    const std::wstring path = std::wstring(folder, length) + L"\\avifil32.dll";
    HMODULE real = LoadLibraryW(path.c_str());
    FARPROC function = real != nullptr ? GetProcAddress(real, kNames[index]) : nullptr;
    if (function == nullptr) {
      ExitProcess(1);
    }
    g_functions[index] = function;
  }
  return g_functions[index];
}

#define FORWARD(index, name)                             \
  extern "C" __declspec(naked) void Forward##index() {   \
    __asm push index                                     \
    __asm call LanHelperForward                          \
    __asm jmp eax                                        \
  }
FORWARDS(FORWARD)

extern "C" {
extern const GUID kIID_IAVIEditStream = {0x00020024, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
extern const GUID kIID_IAVIFile = {0x00020020, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
extern const GUID kIID_IAVIStream = {0x00020021, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
extern const GUID kIID_IGetFrame = {0x00020023, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
}
