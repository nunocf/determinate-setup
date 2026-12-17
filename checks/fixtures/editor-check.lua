-- Loaded with --cmd, before the config, by checks/editor.nix. Writes "PASS"
-- or the list of problems to $CHECK_OUT, then quits.
local spec = vim.json.decode(table.concat(vim.fn.readfile(vim.env.CHECK_SPEC), "\n"))
local problems = {}
local function problem(fmt, ...)
	table.insert(problems, fmt:format(...))
end

local function allowed(msg)
	for _, pattern in ipairs(spec.allowed_notifications) do
		if msg:find(pattern, 1, true) then
			return true
		end
	end
	return false
end

-- Warnings and errors, whoever reports them, are problems; so is any prompt,
-- which is answered with "cancel" instead of waiting for input.
local function watch_notify()
	vim.ui.select = function(items, opts, on_choice)
		problem("prompt: %s %s", tostring(opts and opts.prompt), vim.inspect(items))
		on_choice(nil, nil)
	end
	vim.ui.input = function(opts, on_confirm)
		problem("prompt: %s", tostring(opts and opts.prompt))
		on_confirm(nil)
	end
	vim.notify = function(msg, level)
		msg = tostring(msg)
		if (level or vim.log.levels.INFO) >= vim.log.levels.WARN and not allowed(msg) then
			problem("notification: %s", msg)
		end
	end
end
watch_notify()

local deprecate = vim.deprecate
vim.deprecate = function(name, alternative, version, plugin, ...)
	problem(
		"deprecated: %s (use %s; %s %s)",
		name,
		tostring(alternative),
		tostring(plugin or "nvim"),
		tostring(version)
	)
	return deprecate(name, alternative, version, plugin, ...)
end

local function wait(ms, cond)
	vim.wait(ms, cond, 100)
end

local function check_startup()
	if vim.v.errmsg ~= "" then
		problem("startup error: %s", vim.v.errmsg)
	end
	local messages = vim.api.nvim_exec2("messages", { output = true }).output
	for line in messages:gmatch("[^\n]+") do
		if line:find("rror") or line:find("eprecat") then
			problem("startup message: %s", line)
		end
	end
end

-- C5: each snacks module is on or off as configured.
local function check_snacks()
	for module, want in pairs(spec.snacks) do
		local got = Snacks.config[module] and Snacks.config[module].enabled
		if got ~= want then
			problem("snacks.%s: enabled is %s, config says %s", module, tostring(got), tostring(want))
		end
	end
end

-- C3: filetype, treesitter parser, language server and formatters.
local function check_languages()
	local conform = require("conform")
	for lang, s in pairs(spec.languages) do
		vim.cmd("edit " .. vim.fn.fnameescape(s.file))
		local buf = vim.api.nvim_get_current_buf()
		if not pcall(vim.treesitter.get_parser, buf) then
			problem("%s: no treesitter parser for filetype %q", lang, vim.bo[buf].filetype)
		end
		for _, f in ipairs(conform.list_formatters_to_run(buf)) do
			if not f.available then
				problem("%s: formatter %s unavailable (%s)", lang, f.name, tostring(f.available_msg))
			end
		end
		if s.lsp ~= vim.NIL then
			wait(30000, function()
				return #vim.lsp.get_clients({ bufnr = buf, name = s.lsp }) > 0
			end)
			if #vim.lsp.get_clients({ bufnr = buf, name = s.lsp }) == 0 then
				problem("%s: language server %s did not attach", lang, s.lsp)
			end
		end
	end
	-- Let servers report start-up failures before moving on.
	wait(3000)
end

-- C4: each linter runs and reports the known problem in its sample.
local function check_linters()
	local lint = require("lint")
	for linter, file in pairs(spec.linters) do
		vim.cmd("edit " .. vim.fn.fnameescape(file))
		local buf = vim.api.nvim_get_current_buf()
		local ns = lint.get_namespace(linter)
		local before = #problems
		-- Through the config's own trigger (nvf_lint, run on save), restricted
		-- to this linter.
		local by_ft = lint.linters_by_ft[vim.bo[buf].filetype]
		lint.linters_by_ft[vim.bo[buf].filetype] = { linter }
		nvf_lint(buf)
		lint.linters_by_ft[vim.bo[buf].filetype] = by_ft
		wait(30000, function()
			return #vim.diagnostic.get(buf, { namespace = ns }) > 0 or #problems > before
		end)
		if #vim.diagnostic.get(buf, { namespace = ns }) == 0 then
			problem("linter %s reported nothing for %s", linter, file)
		end
	end
end

vim.api.nvim_create_autocmd("VimEnter", {
	once = true,
	callback = function()
		vim.schedule(function()
			check_startup()
			-- Plugins (snacks, noice) replace vim.notify during startup.
			watch_notify()
			local ok, err = pcall(function()
				check_snacks()
				check_languages()
				check_linters()
			end)
			if not ok then
				problem("check crashed: %s", err)
			end
			vim.fn.writefile(#problems == 0 and { "PASS" } or problems, vim.env.CHECK_OUT)
			vim.cmd("qall!")
		end)
	end,
})
