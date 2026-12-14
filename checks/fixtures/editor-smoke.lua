assert(vim.v.errmsg == "", vim.v.errmsg)
assert(vim.fn.exists(":CodeCompanionChat") == 0)
assert(vim.fn.maparg("<leader>ac", "n") == "")
local mapping = vim.fn.maparg("<leader>at", "n")
if vim.env.EXPECT_CLAUDE == "1" then
	assert(mapping:find("claude", 1, true), mapping)
else
	assert(mapping == "", mapping)
end
assert(vim.fn.maparg("<leader>ap", "n") ~= "")
assert(require("conform").list_formatters_for_buffer(vim.api.nvim_create_buf(false, true)) ~= nil)
assert(vim.treesitter.language.add("rust"))
assert(vim.g.rustaceanvim.server.cmd[1] == "rust-analyzer")
