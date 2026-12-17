-- Picks the HLS command. Loaded via luaConfigRC.haskell-tools-cleanup
-- (entryAfter haskell-tools-nvim) in nvf.nix, after the plugin's defaults.
--
-- HLS must be built against the project's own GHC, so it comes from the
-- project's dev shell: its wrapper on PATH. Without one, HLS stays off with a
-- warning; the bundled HLS would only fail on a GHC it was not built with
-- ("Couldn't find a working/matching GHC installation", then a restart prompt).
local ht = vim.g.haskell_tools
if type(ht) ~= "table" then
	ht = {}
end
if type(ht.hls) ~= "table" then
	ht.hls = {}
end
if type(ht.tools) ~= "table" then
	ht.tools = {}
end
if type(ht.tools.hover) ~= "table" then
	ht.tools.hover = {}
end

local wrapper = vim.fn.exepath("haskell-language-server-wrapper")

ht.hls.root_dir = nil
ht.hls.enable = nil
ht.hls.filetypes = nil
ht.tools.hover.enable = nil
if wrapper ~= "" then
	ht.hls.cmd = { wrapper, "--lsp" }
else
	ht.hls.auto_attach = false
end
vim.g.haskell_tools = ht

if wrapper == "" then
	vim.api.nvim_create_autocmd("FileType", {
		pattern = { "haskell", "lhaskell" },
		callback = function(args)
			if vim.b[args.buf].warned_missing_hls or vim.bo[args.buf].buftype ~= "" then
				return
			end
			vim.b[args.buf].warned_missing_hls = true
			vim.schedule(function()
				vim.notify(
					"Haskell LSP is off: no haskell-language-server-wrapper on PATH. Start Neovim from a dev shell that provides HLS.",
					vim.log.levels.WARN
				)
			end)
		end,
	})
end
