# Homebrew tap formula (template). Fill url and sha256 from the PyPI sdist after the first release.
class ShellAiHelper < Formula
  include Language::Python::Virtualenv

  desc "AI shell command generator for bash, zsh, fish and PowerShell"
  homepage "https://github.com/NHTanvir/shell-ai-helper"
  url "https://files.pythonhosted.org/packages/source/s/shell-ai-helper/shell_ai_helper-0.1.0.tar.gz"
  sha256 "REPLACE_AFTER_RELEASE"
  license "MIT"

  depends_on "python@3.13"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match "sai", shell_output("#{bin}/sai --version 2>&1")
  end
end
