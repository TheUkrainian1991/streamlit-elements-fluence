import { lazyFrom } from "../../loaderUtils"

// One namespace-lazy loader per @nivo/* package (one chunk per library).
// Exports audited against the installed 0.99.x packages (see task-5-report.md):
// `grep -o 'Responsive[A-Za-z]*' node_modules/@nivo/<pkg>/dist/nivo-<pkg>.mjs | sort -u`
// cross-checked against each package's `dist/types/index.d.ts`.
const ns = (load: () => Promise<any>) => {
  let p: Promise<any> | null = null
  return () => (p ??= load())
}

const bar = ns(() => import("@nivo/bar"))
const boxplot = ns(() => import("@nivo/boxplot"))
const bullet = ns(() => import("@nivo/bullet"))
const bump = ns(() => import("@nivo/bump"))
const calendar = ns(() => import("@nivo/calendar"))
const chord = ns(() => import("@nivo/chord"))
const circlePacking = ns(() => import("@nivo/circle-packing"))
const funnel = ns(() => import("@nivo/funnel"))
const geo = ns(() => import("@nivo/geo"))
const heatmap = ns(() => import("@nivo/heatmap"))
const icicle = ns(() => import("@nivo/icicle"))
const line = ns(() => import("@nivo/line"))
const marimekko = ns(() => import("@nivo/marimekko"))
const network = ns(() => import("@nivo/network"))
// @nivo/parallel-coordinates@0.99.0's published package.json points "types"
// at "./dist/types/index.d.ts", but that directory is absent from the
// tarball (upstream packaging bug — confirmed via `npm pack --dry-run`; the
// published package only ships the .cjs.js/.mjs bundles, no .d.ts). The
// runtime import resolves and works fine; only the type declaration is
// missing, so TS7016 is expected here until upstream ships types.
// @ts-expect-error TS7016 -- see comment above
const parallel = ns(() => import("@nivo/parallel-coordinates"))
const pie = ns(() => import("@nivo/pie"))
const polarBar = ns(() => import("@nivo/polar-bar"))
const radar = ns(() => import("@nivo/radar"))
const radialBar = ns(() => import("@nivo/radial-bar"))
const sankey = ns(() => import("@nivo/sankey"))
const scatterplot = ns(() => import("@nivo/scatterplot"))
const stream = ns(() => import("@nivo/stream"))
const sunburst = ns(() => import("@nivo/sunburst"))
const swarmplot = ns(() => import("@nivo/swarmplot"))
const tree = ns(() => import("@nivo/tree"))
const treemap = ns(() => import("@nivo/treemap"))
const voronoi = ns(() => import("@nivo/voronoi"))
const waffle = ns(() => import("@nivo/waffle"))

// element name -> [namespace loader, export name]
const registry: Record<string, [() => Promise<any>, string]> = {
  AreaBump: [bump, "ResponsiveAreaBump"],
  Bar: [bar, "ResponsiveBar"],
  BarCanvas: [bar, "ResponsiveBarCanvas"],
  BoxPlot: [boxplot, "ResponsiveBoxPlot"],
  Bullet: [bullet, "ResponsiveBullet"],
  Bump: [bump, "ResponsiveBump"],
  Calendar: [calendar, "ResponsiveCalendar"],
  CalendarCanvas: [calendar, "ResponsiveCalendarCanvas"],
  Chord: [chord, "ResponsiveChord"],
  ChordCanvas: [chord, "ResponsiveChordCanvas"],
  Choropleth: [geo, "ResponsiveChoropleth"],
  ChoroplethCanvas: [geo, "ResponsiveChoroplethCanvas"],
  // Backwards-compat typo aliases from 2.x:
  Chroropleth: [geo, "ResponsiveChoropleth"],
  ChroroplethCanvas: [geo, "ResponsiveChoroplethCanvas"],
  CirclePacking: [circlePacking, "ResponsiveCirclePacking"],
  CirclePackingCanvas: [circlePacking, "ResponsiveCirclePackingCanvas"],
  CirclePackingHtml: [circlePacking, "ResponsiveCirclePackingHtml"],
  Funnel: [funnel, "ResponsiveFunnel"],
  GeoMap: [geo, "ResponsiveGeoMap"],
  GeoMapCanvas: [geo, "ResponsiveGeoMapCanvas"],
  HeatMap: [heatmap, "ResponsiveHeatMap"],
  HeatMapCanvas: [heatmap, "ResponsiveHeatMapCanvas"],
  Icicle: [icicle, "ResponsiveIcicle"],
  IcicleHtml: [icicle, "ResponsiveIcicleHtml"],
  Line: [line, "ResponsiveLine"],
  LineCanvas: [line, "ResponsiveLineCanvas"],
  Marimekko: [marimekko, "ResponsiveMarimekko"],
  Network: [network, "ResponsiveNetwork"],
  NetworkCanvas: [network, "ResponsiveNetworkCanvas"],
  ParallelCoordinates: [parallel, "ResponsiveParallelCoordinates"],
  ParallelCoordinatesCanvas: [parallel, "ResponsiveParallelCoordinatesCanvas"],
  Pie: [pie, "ResponsivePie"],
  PieCanvas: [pie, "ResponsivePieCanvas"],
  PolarBar: [polarBar, "ResponsivePolarBar"],
  Radar: [radar, "ResponsiveRadar"],
  RadialBar: [radialBar, "ResponsiveRadialBar"],
  Sankey: [sankey, "ResponsiveSankey"],
  ScatterPlot: [scatterplot, "ResponsiveScatterPlot"],
  ScatterPlotCanvas: [scatterplot, "ResponsiveScatterPlotCanvas"],
  Stream: [stream, "ResponsiveStream"],
  Sunburst: [sunburst, "ResponsiveSunburst"],
  SwarmPlot: [swarmplot, "ResponsiveSwarmPlot"],
  SwarmPlotCanvas: [swarmplot, "ResponsiveSwarmPlotCanvas"],
  TimeRange: [calendar, "ResponsiveTimeRange"],
  Tree: [tree, "ResponsiveTree"],
  TreeCanvas: [tree, "ResponsiveTreeCanvas"],
  TreeMap: [treemap, "ResponsiveTreeMap"],
  TreeMapCanvas: [treemap, "ResponsiveTreeMapCanvas"],
  TreeMapHtml: [treemap, "ResponsiveTreeMapHtml"],
  Voronoi: [voronoi, "ResponsiveVoronoi"],
  Waffle: [waffle, "ResponsiveWaffle"],
  WaffleCanvas: [waffle, "ResponsiveWaffleCanvas"],
  WaffleHtml: [waffle, "ResponsiveWaffleHtml"],
}

const cached: ElementsRecord = {}

const loadNivo: ElementsLoader = element => {
  const entry = registry[element]
  if (!entry) return undefined as any
  if (!cached[element]) {
    cached[element] = lazyFrom(entry[0], entry[1], "chartNivo")
  }
  return cached[element]
}

export default loadNivo
