#pragma once

#include <filesystem>
#include <map>
#include <optional>
#include <string>
#include <tuple>
#include <vector>

namespace pafio
{

struct RegistryMaterializationResult
{
  std::string registry_root;
  std::string package_name;
  std::string version;
  std::string sha256;
  std::filesystem::path snapshot_root;
};

class RegistryMaterializationSession
{
public:
  RegistryMaterializationResult Materialize(
      const std::string &registry_root,
      const std::string &package_name,
      const std::string &version,
      bool offline,
      const std::optional<std::string> &locked_sha256 = std::nullopt);

private:
  // Share online metadata only within this resolution and the same request context.
  using RequestContext = std::tuple<std::filesystem::path, std::string, std::vector<std::string>>;
  std::map<RequestContext, std::map<std::string, std::string>> online_objects_;
};

RegistryMaterializationResult MaterializeRegistryPackage(
    const std::string &registry_root,
    const std::string &package_name,
    const std::string &version,
    bool offline,
    const std::optional<std::string> &locked_sha256 = std::nullopt);

}  // namespace pafio
