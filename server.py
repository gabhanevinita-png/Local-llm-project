"""Token Saver MCP server: count tokens, optimize prompts, serve a savings dashboard."""
import json, pathlib
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

import db
from optimizer import count_tokens, optimize, compare, exact

mcp = FastMCP("Token Saver", host="0.0.0.0", port=8001)
HTML = pathlib.Path(__file__).parent / "static" / "dashboard.html"


def log(title, **rows):
    print("\n" + "=" * 50 + f"\n{title:^50}\n" + "=" * 50)
    for k, v in rows.items():
        print(f"\n{k.upper().replace('_', ' ')}:\n{v}")
    print("\n" + "=" * 50, flush=True)


@mcp.tool()
def count_prompt_tokens(prompt: str) -> dict:
    """Count the tokens in a prompt (exact tokenizer count if tiktoken is installed)."""
    n = count_tokens(prompt)
    db.add(prompt, None, n, n, "count", "counted")
    log("TOKEN COUNTER", prompt=prompt, token_count=n)
    return {"tokens": n, "method": "tiktoken" if exact() else "estimate (chars/4)"}


@mcp.tool()
def optimize_prompt(prompt: str, mode: str = "safe") -> dict:
    """Shorten a prompt without changing its meaning. mode: 'safe' or 'aggressive'.
    Show the user the before/after, then call use_optimized_prompt only if they approve."""
    mode = "aggressive" if mode == "aggressive" else "safe"
    r = compare(prompt, optimize(prompt, mode))
    eid = db.add(prompt, r["optimized"], r["original_tokens"], r["optimized_tokens"], mode, "pending")
    log("TOKEN OPTIMIZER", original_prompt=prompt, original_tokens=r["original_tokens"],
        optimized_prompt=r["optimized"], optimized_tokens=r["optimized_tokens"],
        tokens_saved=r["tokens_saved"], reduction=f'{r["reduction_pct"]}%', user_approval="PENDING")
    return {"id": eid, **r, "next": "Ask the user to approve, then call use_optimized_prompt(id)."}


@mcp.tool()
def use_optimized_prompt(id: int) -> dict:
    """Record that the user approved an optimized prompt. Savings only count after approval."""
    row = db.get(id)
    if not row or not row["optimized"]:
        return {"error": "Unknown optimization id."}
    db.set_status(id, "approved")
    log("USER APPROVAL", optimization_id=id, status="APPROVED", tokens_saved=row["orig_tokens"] - row["opt_tokens"])
    return {"approved": True, "prompt_to_use": row["optimized"]}


@mcp.tool()
def get_savings_report() -> dict:
    """Totals: tokens saved, estimated compute (FLOPs) and energy (Wh) saved."""
    s = db.stats()
    return {k: s[k] for k in ("approved_prompts", "tokens_saved", "reduction_pct",
                              "flops_saved", "wh_saved", "pending_tokens")}


@mcp.custom_route("/dashboard", methods=["GET"])
async def dashboard(_: Request):
    return HTMLResponse(HTML.read_text(encoding="utf-8"))


@mcp.custom_route("/api/stats", methods=["GET"])
async def api_stats(_: Request):
    return JSONResponse(db.stats())


if __name__ == "__main__":
    print("MCP endpoint : http://localhost:8001/mcp\nDashboard    : http://localhost:8001/dashboard")
    mcp.run(transport="streamable-http")
