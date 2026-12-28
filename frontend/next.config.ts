import type { NextConfig } from "next";

const apiOrigin = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${apiOrigin}/api/:path*`,
      },
      {
        source: "/docs",
        destination: `${apiOrigin}/docs`,
      },
      {
        source: "/openapi.json",
        destination: `${apiOrigin}/openapi.json`,
      },
    ];
  },
};

export default nextConfig;
