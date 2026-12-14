#include "PafioCore/RuntimeConfig.hpp"
#include <iostream>
#include <nlohmann/json.hpp>

int main() {
  const pafio::RuntimeConfigOperation operation;
  const auto &c = pafio::OperationConfig();
  std::cout << nlohmann::json{
    {"max_stdout_bytes", c.max_stdout_bytes}, {"max_stderr_bytes", c.max_stderr_bytes},
    {"connect_timeout_seconds", c.connect_timeout_seconds},
    {"metadata_max_bytes", c.metadata_max_bytes}, {"artifact_max_bytes", c.artifact_max_bytes}
  }.dump();
}
