#include "PafioCore/ToolPaths.hpp"

#include "PafioCore/Errors.hpp"
#include "PafioCore/Process.hpp"

#include <cstdlib>
#include <initializer_list>
#include <mutex>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

#if !defined(_WIN32)
#include <unistd.h>
#endif

namespace
{

std::mutex g_tool_paths_mutex;

bool IsExecutableFile(const std::filesystem::path &path)
{
  std::error_code ec;
  if (!std::filesystem::is_regular_file(path, ec) || ec)
  {
    return false;
  }
#if defined(_WIN32)
  return true;
#else
  return ::access(path.c_str(), X_OK) == 0;
#endif
}

std::string ResolveOnPath(const std::string &name)
{
  const char *path_env = std::getenv("PATH");
  if (path_env == nullptr || *path_env == '\0')
  {
    throw pafio::FetchError("PATH is empty; cannot resolve tool '" + name + "'");
  }
  std::stringstream stream(path_env);
  std::string entry;
#if defined(_WIN32)
  const char delimiter = ';';
#else
  const char delimiter = ':';
#endif
  while (std::getline(stream, entry, delimiter))
  {
    if (entry.empty())
    {
      continue;
    }
    const std::filesystem::path candidate = std::filesystem::path(entry) / name;
    if (IsExecutableFile(candidate))
    {
      return pafio::ProcessPathString(std::filesystem::weakly_canonical(candidate));
    }
#if defined(_WIN32)
    const std::filesystem::path candidate_exe = std::filesystem::path(entry) / (name + ".exe");
    if (IsExecutableFile(candidate_exe))
    {
      return pafio::ProcessPathString(std::filesystem::weakly_canonical(candidate_exe));
    }
#endif
  }
  throw pafio::FetchError("failed to resolve absolute path for tool '" + name + "' on PATH");
}

const std::string &ResolveTool(const char *env_name, const char *default_name, std::string &slot,
                               std::initializer_list<std::string_view> preferred_paths = {})
{
  std::lock_guard<std::mutex> lock(g_tool_paths_mutex);
  if (!slot.empty())
  {
    return slot;
  }
  if (const char *override_path = std::getenv(env_name); override_path != nullptr && *override_path != '\0')
  {
    const std::filesystem::path path(override_path);
    if (!std::filesystem::path(override_path).is_absolute())
    {
      throw pafio::FetchError(std::string(env_name) + " must be an absolute path");
    }
    if (!IsExecutableFile(path))
    {
      throw pafio::FetchError(std::string(env_name) + " does not point to an executable: " + override_path);
    }
    slot = pafio::ProcessPathString(std::filesystem::weakly_canonical(path));
    return slot;
  }
  for (const std::string_view preferred : preferred_paths)
  {
    const std::filesystem::path path(preferred);
    if (IsExecutableFile(path))
    {
      slot = pafio::ProcessPathString(std::filesystem::weakly_canonical(path));
      return slot;
    }
  }
  slot = ResolveOnPath(default_name);
  return slot;
}

std::string g_curl;
std::string g_git;
std::string g_tar;
std::string g_openssl;

#if defined(__APPLE__)
bool ReportsLibreSsl(const std::string &program)
{
  const pafio::ProcessResult result = pafio::RunProcessChecked({
      .program = program,
      .args = {"version"},
      .search_path = false,
      .timeout = pafio::kExternalProcessProbeTimeout,
      .max_stdout_bytes = 4096,
      .max_stderr_bytes = 4096,
      .error_context = "openssl version probe",
  });
  return result.exit_code != 0 || result.stdout_text.find("LibreSSL") != std::string::npos;
}
#endif

}  // namespace

namespace pafio
{

const std::string &ResolvedCurlPath()
{
  return ResolveTool("PAFIO_CURL", "curl", g_curl);
}

const std::string &ResolvedGitPath()
{
  return ResolveTool("PAFIO_GIT", "git", g_git);
}

const std::string &ResolvedTarPath()
{
  return ResolveTool("PAFIO_TAR", "tar", g_tar);
}

std::vector<std::string> TarLocalFileArgs(std::vector<std::string> args)
{
  // GNU tar parses an archive operand of the form 'C:\...' as remote
  // 'host:path' syntax and fails with "Cannot connect to C: resolve failed";
  // --force-local pins local interpretation. bsdtar rejects the option, so
  // emit it only when the resolved tar identifies itself as GNU. The resolved
  // tar path cannot change once cached, so the probe result is a
  // process-wide constant.
  static const bool gnu_tar = [] {
    const pafio::ProcessResult probe = pafio::RunProcessChecked({
        .program = ResolvedTarPath(),
        .args = {"--version"},
        .search_path = false,
        .timeout = pafio::kExternalProcessProbeTimeout,
        .max_stdout_bytes = 4096,
        .max_stderr_bytes = 4096,
        .error_context = "tar flavor probe",
    });
    return probe.exit_code == 0 && probe.stdout_text.find("GNU tar") != std::string::npos;
  }();
  if (gnu_tar)
  {
    args.insert(args.begin(), "--force-local");
  }
  return args;
}

const std::string &ResolvedOpenSslPath()
{
#if defined(__APPLE__)
  // Stock macOS ships LibreSSL as `openssl`, whose pkeyutl rejects the -rawin
  // option Ed25519 verification requires. A provisioned Homebrew openssl@3 keg
  // is not necessarily linked onto PATH, so check its standard install
  // locations before PATH and reject a LibreSSL result with a remediation hint.
  static const std::initializer_list<std::string_view> kBrewedOpenSslKegs = {
      "/opt/homebrew/opt/openssl@3/bin/openssl",
      "/usr/local/opt/openssl@3/bin/openssl",
  };
  const std::string &resolved = ResolveTool("PAFIO_OPENSSL", "openssl", g_openssl, kBrewedOpenSslKegs);
  if (ReportsLibreSsl(resolved))
  {
    const std::string culprit = resolved;
    g_openssl.clear();
    throw pafio::FetchError(
        "resolved openssl '" + culprit +
        "' is LibreSSL, which lacks 'pkeyutl -rawin' support; install OpenSSL 3 "
        "(for example 'brew install openssl@3') or set PAFIO_OPENSSL to a compatible binary");
  }
  return resolved;
#else
  return ResolveTool("PAFIO_OPENSSL", "openssl", g_openssl);
#endif
}

}  // namespace pafio
