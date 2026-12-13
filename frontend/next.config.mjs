/** @type {import('next').NextConfig} */
const nextConfig = {
  skipTrailingSlashRedirect: true,
  experimental: {
    // how long the /api proxy waits for Django, in milliseconds. The default
    // is 30 seconds, but an agent question that calls several tools can take
    // longer, so the agent tab would show an error while Django was still working.
    proxyTimeout: 120000,
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/api/:path*/",
    },
  ];
  }
};

export default nextConfig;
