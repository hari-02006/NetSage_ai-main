import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: ["/", "/about"],
        disallow: ["/cases", "/dashboard", "/intake", "/login", "/signup", "/profile"],
      },
    ],
  };
}