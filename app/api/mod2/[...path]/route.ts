import { NextRequest, NextResponse } from "next/server";

type Context = { params: Promise<{ path: string[] }> };

async function forward(request: NextRequest, context: Context) {
  const { path } = await context.params;
  const endpoint = path.join("/");
  if (!/^(health|foods|assess)$/.test(endpoint)) {
    return NextResponse.json({ detail: "Unknown Module 2 endpoint" }, { status: 404 });
  }

  const primary =
    process.env.POSHAN_MOD2_API_BASE_URL ||
    process.env.NEXT_PUBLIC_MOD2_API_BASE_URL ||
    "http://127.0.0.1:8002";
  const candidates = [primary.replace(/\/$/, ""), "http://127.0.0.1:8000"];

  const bodyText = request.method === "POST" ? await request.text() : undefined;

  for (const base of candidates) {
    try {
      const targetUrl = `${base}/${endpoint}${request.nextUrl.search}`;
      const upstream = await fetch(targetUrl, {
        method: request.method,
        cache: "no-store",
        ...(request.method === "POST"
          ? { headers: { "Content-Type": "application/json" }, body: bodyText }
          : {}),
      });
      if (upstream.status === 404 && base === "http://127.0.0.1:8000") {
        continue;
      }
      return new NextResponse(await upstream.text(), {
        status: upstream.status,
        headers: { "Content-Type": "application/json" },
      });
    } catch {
      continue;
    }
  }

  return NextResponse.json(
    {
      detail:
        "PoshanAI Module 2 service unavailable. Start it on port 8002: uvicorn poshanai.api.main:app --port 8002",
    },
    { status: 503 }
  );
}

export const GET = forward;
export const POST = forward;
