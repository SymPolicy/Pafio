#include "PafioCore/RuntimeConfig.hpp"
#include "PafioCore/Paths.hpp"

#include <algorithm>
#include <array>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <limits>
#include <mutex>
#include <optional>
#include <string>
#include <string_view>
#include <toml++/toml.hpp>

namespace pafio {
namespace {
struct Field {
  std::string_view section, key;
  uint32_t RuntimeConfig::*member;
};
constexpr Field fields[] = {
  {"process", "max_stdout_bytes", &RuntimeConfig::max_stdout_bytes},
  {"process", "max_stderr_bytes", &RuntimeConfig::max_stderr_bytes},
  {"network", "connect_timeout_seconds", &RuntimeConfig::connect_timeout_seconds},
  {"registry", "metadata_max_bytes", &RuntimeConfig::metadata_max_bytes},
  {"registry", "artifact_max_bytes", &RuntimeConfig::artifact_max_bytes}
};

RuntimeConfig Parse(std::string_view bytes, RuntimeConfig result) {
  const auto document = toml::parse(bytes);
  for (const auto &[section, node] : document) {
    bool known = false;
    for (auto field : fields) known |= field.section == section.str();
    if (!known || !node.is_table()) throw std::invalid_argument("invalid section");
    for (const auto &[key, value] : *node.as_table()) {
      const auto *field = std::find_if(std::begin(fields), std::end(fields), [&](auto f) {
        return f.section == section.str() && f.key == key.str();
      });
      const auto n = value.value_exact<int64_t>();
      if (field == std::end(fields) || !n || *n < 1 || *n > std::numeric_limits<uint32_t>::max())
        throw std::invalid_argument("unknown key or invalid integer");
      result.*(field->member) = static_cast<uint32_t>(*n);
    }
  }
  return result;
}

const RuntimeConfig &Defaults() {
  static const auto defaults = Parse(
#include "EmbeddedRuntimeConfig.inc"
      , {});
  return defaults;
}

std::shared_ptr<const RuntimeConfig> Reload() {
  static std::mutex mutex;
  static std::filesystem::path source;
  static std::optional<std::string> checked;
  static auto current = std::make_shared<const RuntimeConfig>(Defaults());
  const std::lock_guard guard(mutex);
  const auto *override_path = std::getenv("PAFIO_CONFIG");
  const auto home = ResolveOptionalPafioHome();
  const auto path = override_path && *override_path ? std::filesystem::absolute(override_path)
      : home ? *home / "config.toml" : std::filesystem::path{};
  if (source != path) {
    source = path;
    checked.reset();
    current = std::make_shared<const RuntimeConfig>(Defaults());
  }
  try {
    if (path.empty() || !std::filesystem::exists(path)) {
      if (checked) current = std::make_shared<const RuntimeConfig>(Defaults());
      checked.reset();
      return current;
    }
    if (!std::filesystem::is_regular_file(path)) throw std::invalid_argument("not a regular file");
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::invalid_argument("file unavailable");
    std::array<char, 65537> buffer;
    in.read(buffer.data(), buffer.size());
    if (in.bad() || in.gcount() == buffer.size()) throw std::invalid_argument("invalid file size");
    std::string bytes(buffer.data(), static_cast<size_t>(in.gcount()));
    if (!checked || *checked != bytes) {
      checked = std::move(bytes);
      current = std::make_shared<const RuntimeConfig>(Parse(*checked, Defaults()));
    }
  } catch (const std::exception &) {
    std::cerr << "warning: rejected Pafio runtime configuration; retaining the last valid snapshot\n";
  }
  return current;
}
thread_local std::shared_ptr<const RuntimeConfig> pinned;
}
RuntimeConfigOperation::RuntimeConfigOperation() : previous_(pinned) {
  if (!pinned) pinned = Reload();
}
RuntimeConfigOperation::~RuntimeConfigOperation() { pinned = std::move(previous_); }
const RuntimeConfig &OperationConfig() { return pinned ? *pinned : Defaults(); }
}
