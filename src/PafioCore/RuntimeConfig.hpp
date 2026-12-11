#pragma once

#include <cstdint>
#include <memory>

namespace pafio
{
struct RuntimeConfig {
  uint32_t max_stdout_bytes{}, max_stderr_bytes{};
  uint32_t connect_timeout_seconds{};
  uint32_t metadata_max_bytes{}, artifact_max_bytes{};
};

class RuntimeConfigOperation {
public:
  RuntimeConfigOperation();
  ~RuntimeConfigOperation();
  RuntimeConfigOperation(const RuntimeConfigOperation &) = delete;
  RuntimeConfigOperation &operator=(const RuntimeConfigOperation &) = delete;
private:
  std::shared_ptr<const RuntimeConfig> previous_;
};

const RuntimeConfig &OperationConfig();
}
