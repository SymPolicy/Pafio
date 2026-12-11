#pragma once

#include <filesystem>
#include <string>
#include <vector>

namespace pafio
{

// Resolve curl/git/tar once to absolute process paths. Returned strings use UTF-8 on Windows.
// Security-relevant spawns must use these paths with search_path=false.
const std::string &ResolvedCurlPath();
const std::string &ResolvedGitPath();
const std::string &ResolvedTarPath();
const std::string &ResolvedOpenSslPath();

// Prepends '--force-local' when the resolved tar is GNU tar so an archive
// operand containing a drive-letter colon (Windows 'C:\...' form) is not
// parsed as remote 'host:path' syntax. bsdtar rejects the option, so it is
// emitted only after a 'tar --version' probe reports GNU tar; the probe
// result is cached for the process alongside the resolved tar path.
std::vector<std::string> TarLocalFileArgs(std::vector<std::string> args);

}  // namespace pafio
