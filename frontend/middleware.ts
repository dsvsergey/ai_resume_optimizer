import { withAuth } from "next-auth/middleware";
import { NextResponse } from "next/server";

export default withAuth(
  function middleware() {
    return NextResponse.next();
  },
  {
    callbacks: {
      authorized: ({ token }) => !!token,
    },
    pages: {
      signIn: "/login",
    },
  },
);

// Protect all routes under (app)
export const config = {
  matcher: ["/dashboard/:path*", "/resume/:path*", "/job/:path*", "/optimize/:path*", "/results/:path*", "/billing/:path*"],
};
