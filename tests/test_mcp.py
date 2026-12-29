"""Tests for Glintmail's stdio MCP server (`glintmail mcp --access read|draft|send`)."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402


class McpServer(unittest.TestCase):
    def test_initialize_and_ping(self):
        init = R.mcp_handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "glintmail")
        self.assertEqual(init["result"]["protocolVersion"], R.MCP_PROTOCOL)
        self.assertIsNone(R.mcp_handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        ping = R.mcp_handle({"jsonrpc": "2.0", "id": 2, "method": "ping"})
        self.assertEqual(ping["result"], {})

    def test_tools_list_respects_access_levels(self):
        read_names = {t["name"] for t in R.mcp_tools_for("read")}
        draft_names = {t["name"] for t in R.mcp_tools_for("draft")}
        send_names = {t["name"] for t in R.mcp_tools_for("send")}
        self.assertIn("search_mail", read_names)
        self.assertNotIn("create_draft", read_names)
        self.assertNotIn("send_draft", read_names)
        self.assertIn("create_draft", draft_names)
        self.assertIn("check_draft", draft_names)
        self.assertNotIn("send_draft", draft_names)
        self.assertIn("send_draft", send_names)

    def test_draft_level_blocks_send_and_send_requires_confirm(self):
        r1 = R.mcp_handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                           "params": {"name": "send_draft", "arguments": {"id": "drafts:1", "confirm": True}}}, level="draft")
        self.assertTrue(r1["result"]["isError"])
        self.assertIn("Access denied", r1["result"]["content"][0]["text"])

        r2 = R.mcp_handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                           "params": {"name": "send_draft", "arguments": {"id": "drafts:1", "confirm": False}}}, level="send")
        self.assertTrue(r2["result"]["isError"])
        self.assertIn("confirm=true", r2["result"]["content"][0]["text"])

    def test_read_tool_dispatches_to_cli(self):
        with mock.patch.object(R, "_mcp_invoke_cli", return_value=(True, '{"rows": []}')) as m:
            r = R.mcp_handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                              "params": {"name": "search_mail", "arguments": {"query": "invoice", "limit": 5}}}, level="read")
        self.assertFalse(r["result"]["isError"])
        self.assertEqual(json.loads(r["result"]["content"][0]["text"]), {"rows": []})
        m.assert_called_once_with(["search", "invoice", "--limit", "5", "--json"])

    def test_claude_plugin_manifests_are_valid_json(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in (".claude-plugin/marketplace.json", ".claude-plugin/plugin.json"):
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                data = json.load(f)
            self.assertIsInstance(data, dict)
        self.assertTrue(os.path.exists(os.path.join(root, "skills", "glintmail", "SKILL.md")))


if __name__ == "__main__":
    unittest.main()
