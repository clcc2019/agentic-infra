import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/agent/:path*",
        destination: `${process.env.NEXT_PUBLIC_AGENT_OS_URL || "http://localhost:8000"}/:path*`,
      },
    ];
  },
};

export default nextConfig;
