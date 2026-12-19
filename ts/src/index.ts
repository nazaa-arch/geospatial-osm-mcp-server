#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { z } from "zod";

const execFileAsync = promisify(execFile);
const PYTHON_BIN = process.env.GEO_OSM_PYTHON || "python";

async function runPythonCli(args: string[]): Promise<string> {
  const { stdout } = await execFileAsync(PYTHON_BIN, ["-m", "geo_osm_mcp", ...args], {
    maxBuffer: 1024 * 1024,
  });
  return stdout.trim();
}

const server = new McpServer({
  name: "geospatial-osm-mcp-server",
  version: "0.1.0",
});

server.tool(
  "geocode_place",
  "Resolve a place name, city, or landmark to latitude/longitude coordinates.",
  {
    query: z.string().min(1),
    limit: z.number().int().min(1).default(5),
    use_osm: z.boolean().default(false),
  },
  async ({ query, limit, use_osm }) => {
    const cliArgs = ["geocode", query, "--limit", String(limit)];
    if (use_osm) cliArgs.push("--osm");
    const output = await runPythonCli(cliArgs);
    return { content: [{ type: "text", text: output }] };
  }
);

server.tool(
  "calculate_distance",
  "Compute great-circle Haversine distance, bearing, and cardinal direction.",
  {
    lat1: z.number().min(-90).max(90),
    lon1: z.number().min(-180).max(180),
    lat2: z.number().min(-90).max(90),
    lon2: z.number().min(-180).max(180),
    unit: z.enum(["km", "m", "mi"]).default("km"),
  },
  async ({ lat1, lon1, lat2, lon2, unit }) => {
    const output = await runPythonCli([
      "distance",
      String(lat1),
      String(lon1),
      String(lat2),
      String(lon2),
      "--unit",
      unit,
    ]);
    return { content: [{ type: "text", text: output }] };
  }
);

server.tool(
  "check_zone",
  "Check whether a coordinate falls inside a delivery/service zone or custom polygon.",
  {
    lat: z.number().min(-90).max(90),
    lon: z.number().min(-180).max(180),
    zone_id: z.string().optional(),
    polygon: z.array(z.tuple([z.number(), z.number()])).optional(),
  },
  async ({ lat, lon, zone_id, polygon }) => {
    const cliArgs = ["zone", String(lat), String(lon)];
    if (zone_id) cliArgs.push("--zone-id", zone_id);
    if (polygon) cliArgs.push("--polygon", JSON.stringify(polygon));
    const output = await runPythonCli(cliArgs);
    return { content: [{ type: "text", text: output }] };
  }
);

server.tool(
  "find_nearby",
  "Find nearby POIs and landmarks within a given radius (km).",
  {
    lat: z.number().min(-90).max(90),
    lon: z.number().min(-180).max(180),
    radius_km: z.number().min(0).default(10),
    category: z.string().optional(),
    limit: z.number().int().min(1).default(5),
  },
  async ({ lat, lon, radius_km, category, limit }) => {
    const cliArgs = [
      "nearby",
      String(lat),
      String(lon),
      "--radius",
      String(radius_km),
      "--limit",
      String(limit),
    ];
    if (category) cliArgs.push("--category", category);
    const output = await runPythonCli(cliArgs);
    return { content: [{ type: "text", text: output }] };
  }
);

async function main(): Promise<void> {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((err) => {
  console.error("Failed to start geospatial-osm-mcp-server:", err);
  process.exit(1);
});
