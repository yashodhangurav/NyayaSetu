import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (pathname.startsWith("/dashboard") || pathname.startsWith("/advocate/")) {
    // Let Next.js App Router RSC/prefetch requests pass cleanly so proxy redirects
    // cannot strip ?_rsc and desynchronize Flight chunk streams in Next 16 dev/prod.
    // Direct document requests still redirect here, and DashboardLayout guards soft nav.
    const isRscOrPrefetch =
      request.headers.get("rsc") === "1" ||
      request.headers.has("next-router-prefetch") ||
      request.headers.get("purpose") === "prefetch";

    if (isRscOrPrefetch) {
      return NextResponse.next();
    }

    const token = request.cookies.get("nyaysetu_token")?.value;
    if (!token) {
      const loginUrl = new URL("/login", request.url);
      loginUrl.searchParams.set("from", pathname);
      return NextResponse.redirect(loginUrl);
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/advocate/:path*"],
};
