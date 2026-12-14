{
  pkgs,
  primaryUser,
  inputs,
  ...
}: {
  home-manager.users.${primaryUser} = {
    home.packages = [
      pkgs.glab
      inputs.devenv.packages.${pkgs.stdenv.hostPlatform.system}.devenv
    ];
    programs.git.includes = map (condition: {
      inherit condition;
      contents.user.email = "nunogcferreira@gmail.com";
    }) ["gitdir:~/src/personal/" "gitdir:~/.config/nix/.git"];
    programs.nvf.settings.vim.keymaps = [
      {
        key = "<leader>at";
        mode = "n";
        desc = "Claude terminal";
        action = "<cmd>lua if vim.fn.executable('claude') == 1 then vim.cmd('TermExec cmd=claude') else vim.notify('Claude is not installed', vim.log.levels.WARN) end<CR>";
      }
    ];
  };
}
