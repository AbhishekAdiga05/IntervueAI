import { getNeonAuth } from "@/lib/neon-auth-server";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

async function handle(
  method: "GET" | "POST" | "PUT" | "DELETE" | "PATCH",
  request: Request,
  context: RouteContext
): Promise<Response> {
  try {
    const handler = getNeonAuth().handler();
    return await handler[method](request, context);
  } catch (error) {
    const message =
      error instanceof Error ? error.message : "Authentication service is not configured.";
    return Response.json({ error: message }, { status: 503 });
  }
}

export const GET = (request: Request, context: RouteContext) =>
  handle("GET", request, context);
export const POST = (request: Request, context: RouteContext) =>
  handle("POST", request, context);
export const PUT = (request: Request, context: RouteContext) =>
  handle("PUT", request, context);
export const DELETE = (request: Request, context: RouteContext) =>
  handle("DELETE", request, context);
export const PATCH = (request: Request, context: RouteContext) =>
  handle("PATCH", request, context);
