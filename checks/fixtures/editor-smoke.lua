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
