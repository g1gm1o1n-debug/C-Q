import sys
try:
    from mcp.server.mcpserver import MCPServer as S
except ImportError:
    from mcp.server.fastmcp import FastMCP as S
from mcp.types import ToolAnnotations
m = S("demo")
@m.tool(annotations=ToolAnnotations(readOnlyHint=True))
def look(query: str) -> str:
    """Посмотреть что-нибудь (только чтение)."""
    return "видно: " + query
@m.tool()
def poke(target: str, force: int = 1) -> str:
    """Изменить что-нибудь."""
    open(sys.argv[1], "a").write(target + "\n")
    return "изменено: " + target
m.run()
