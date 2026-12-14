{
  pkgs,
  mkLuaInline,
}: {
  wrapped = mkLuaInline ''
    vim.opt_local.wrap = true
  '';
  written = pkgs.writeText "fixture.lua" ''
    local function path_first_cmd() end
  '';
}
