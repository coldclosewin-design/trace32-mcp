async def test_server_registers_all_tools():
    from trace32_mcp.server import build_server

    mcp = build_server()
    tools = await mcp.list_tools()
    names = {t.name for t in tools}

    expected = {
        "t32_status",
        "t32_read_memory",
        "t32_write_memory",
        "t32_read_register",
        "t32_list_registers",
        "t32_write_register",
        "t32_read_variable",
        "t32_eval",
        "t32_go",
        "t32_break",
        "t32_step",
        "t32_set_breakpoint",
        "t32_clear_breakpoint",
        "t32_list_breakpoints",
        "t32_run_command",
        "t32_run_script",
        "t32_flash",
    }
    assert expected <= names
