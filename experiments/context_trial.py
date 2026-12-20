"""Isolated context-mode MCP trial. No hooks, shell tools or remote services."""
import argparse
import asyncio
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def trial(server):
    assert json.loads(server.with_name("package.json").read_text())["version"] == "2.2.22"
    doc = "\n".join(f"## Trial row {i}\n\nA synthetic record about greenhouse fan inspection {i}. "
                    f"Decision reference willow{i:04d}. Review month {1+i%12}.\n" for i in range(250))
    with tempfile.TemporaryDirectory() as d:
        env = {"HOME": d, "PATH": os.environ["PATH"], "TMPDIR": d, "XDG_CONFIG_HOME": d,
               "XDG_DATA_HOME": d, "NO_COLOR": "1", "CI": "true"}
        settings = StdioServerParameters(command=shutil.which("node"), args=[str(server), "--agent", "codex"],
                                         env=env, cwd=d)
        async with stdio_client(settings) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            tools = {t.name for t in (await session.list_tools()).tools}
            assert {"ctx_index","ctx_search"} <= tools
            start = time.perf_counter()
            idx = await session.call_tool("ctx_index", {"content":doc, "source":"synthetic-trial"})
            if idx.isError:
                raise RuntimeError(idx.content)
            ms = (time.perf_counter()-start)*1000
            rows = []
            for i in (21, 82, 145, 203, 242):
                query = f"willow{i:04d}"
                t = time.perf_counter()
                answer = await session.call_tool("ctx_search", {"queries":[query]})
                if answer.isError:
                    raise RuntimeError(answer.content)
                elapsed = round((time.perf_counter()-t)*1000,2)
                value = "\n".join(c.text for c in answer.content)
                match = f"Decision reference {query}. Review month {1+i%12}." in value
                rows.append(dict(hit=match,context_bytes=len(value.encode()),ms=elapsed))
                if not match:
                    print(value[:190], file=__import__('sys').stderr)
            print(json.dumps(dict(package="context-mode@2.2.22",index_ms=round(ms,2),
                                  full_text_bytes=len(doc.encode()),results=rows),indent=2))
            if not all(row["hit"] for row in rows):
                raise SystemExit(1)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("server",type=Path)
    asyncio.run(asyncio.wait_for(trial(parser.parse_args().server.resolve()),timeout=40))
