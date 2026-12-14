#include <gtest/gtest.h>
#include "BuildTestSupport.hpp"
#include "PafioCore/RuntimeConfig.hpp"
#include "PafioCore/Process.hpp"

TEST(RuntimeConfig, PinsEachOperationAndRetainsLastGoodOnRejectedReload) {
  using namespace pafio::testsupport;
  const auto path = MakeTempDir("operation-config") / "config.toml";
  const ScopedEnvVar selected("PAFIO_CONFIG", path.string());
  WriteFile(path, "[process]\nmax_stdout_bytes = 10");
  {
    const pafio::RuntimeConfigOperation operation;
    EXPECT_EQ(pafio::ProcessRequest{}.max_stdout_bytes, 10);
    WriteFile(path, "[process]\nmax_stdout_bytes = 11");
    const pafio::RuntimeConfigOperation nested;
    EXPECT_EQ(pafio::ProcessRequest{}.max_stdout_bytes, 10);
  }
  {
    const pafio::RuntimeConfigOperation operation;
    EXPECT_EQ(pafio::ProcessRequest{}.max_stdout_bytes, 11);
  }
  WriteFile(path, "[process]\nextra = true");
  testing::internal::CaptureStderr();
  const pafio::RuntimeConfigOperation operation;
  EXPECT_EQ(pafio::ProcessRequest{}.max_stdout_bytes, 11);
  EXPECT_NE(testing::internal::GetCapturedStderr().find("rejected"), std::string::npos);
}
