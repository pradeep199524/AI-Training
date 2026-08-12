import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: {
    // @ts-ignore: turbopack is a valid option but missing from current NextConfig types
    turbopack: {
      root: 'C:/Project/AI-Training', 
    },
  },
};

export default nextConfig;