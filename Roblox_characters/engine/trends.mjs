#!/usr/bin/env node
import { readFile, mkdir, open, unlink } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const DAY_MS = 86_400_000;
const PLATFORMS = ['youtube', 'tiktok', 'instagram'];
const CAVEATS = [
  'Roblox relevance requires an explicit Roblox token in the supplied source title/description or manually supplied robloxEvidence with a source URL and note. Creator names and analyst annotations alone do not establish relevance.',
  'Views/day is an indicative lifetime average at observation time: views / max(1, days between publication and observation). It is not velocity, acceleration, retention, or proof of virality.',
  'A single snapshot cannot establish growth or acceleration. Missing public metrics and dates remain unknown; no values are invented.',
  'Duration <=180 seconds identifies a short-video candidate only. Neither duration, a Shorts URL, nor metadata confirms vertical format or actual Shorts eligibility/distribution.',
  'Metadata does not establish the actual hook, motion, visuals, or audio. Hooks, techniques, formats, and visual/audio observations are manually supplied, unverified annotations.',
  'TikTok and Instagram are import-only. Automatic discovery uses YouTube API metadata, not playback or inspection of footage/audio.',
  'Repeated sampled patterns describe this sample only, not global trends. Creator counts use supplied identifiers; names may be ambiguous.',
  'This report ranks evidence only; it does not copy plots or trigger production, voice generation, or rendering.',
];

export class SafeError extends Error {}
function fail(message) { throw new SafeError(message); }
function supplied(value) { return value !== undefined && value !== null; }
function text(value, field, optional = false) {
  if (!supplied(value) && optional) return null;
  if (typeof value !== 'string' || !value.trim()) fail(`${field} must be nonempty text.`);
  return value.trim();
}
function metric(value, field) {
  if (!supplied(value)) return null;
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) fail(`${field} must be a finite nonnegative number.`);
  return value;
}
function instant(value, field, optional = true) {
  if (!supplied(value) && optional) return null;
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?(?:Z|[+-]\d{2}:\d{2}))?$/.test(value)) fail(`${field} must be an ISO date or timestamp with timezone.`);
  if (value.length > 10 && (Number(value.slice(11, 13)) > 23 || Number(value.slice(14, 16)) > 59 || Number(value.slice(17, 19)) > 59)) fail(`${field} must be a valid date.`);
  const parsed = Date.parse(value);
  const calendar = Date.parse(`${value.slice(0, 10)}T00:00:00Z`);
  if (!Number.isFinite(parsed) || !Number.isFinite(calendar) || new Date(calendar).toISOString().slice(0, 10) !== value.slice(0, 10)) fail(`${field} must be a valid date.`);
  return new Date(parsed).toISOString();
}

export function sourceUrl(value) {
  if (typeof value !== 'string' || !/^https?:\/\//i.test(value)) fail('Source URLs must be absolute HTTP(S) URLs.');
  let url;
  try { url = new URL(value); } catch { fail('Source URLs must be absolute HTTP(S) URLs.'); }
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) fail('Source URLs must be absolute HTTP(S) URLs without credentials.');
  for (const name of url.searchParams.keys()) {
    if (/(?:key|token|secret|password|authorization|signature|credential)/i.test(name)) fail('Source URLs must not contain credential parameters.');
  }
  return url;
}

export function canonicalizeVideoUrl(value, declaredPlatform) {
  const url = sourceUrl(value);
  const host = url.hostname.toLowerCase();
  const parts = url.pathname.split('/').filter(Boolean);
  let platform, id, canonicalUrl;
  if (['youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com', 'youtu.be', 'www.youtu.be'].includes(host)) {
    platform = 'youtube';
    id = host.endsWith('youtu.be') && parts.length === 1 ? parts[0] : parts[0] === 'watch' && parts.length === 1 ? url.searchParams.get('v') : ['shorts', 'embed', 'live'].includes(parts[0]) && parts.length === 2 ? parts[1] : null;
    if (!/^[\w-]{11}$/.test(id ?? '')) fail('YouTube URL must identify a video.');
    canonicalUrl = `https://www.youtube.com/watch?v=${id}`;
  } else if (['tiktok.com', 'www.tiktok.com', 'm.tiktok.com'].includes(host)) {
    platform = 'tiktok';
    if (parts.length === 3 && /^@[A-Za-z0-9_.]+$/.test(parts[0] ?? '') && parts[1] === 'video' && /^\d+$/.test(parts[2] ?? '')) {
      id = parts[2];
      canonicalUrl = `https://www.tiktok.com/${parts[0]}/video/${id}`;
    } else fail('TikTok URL must identify a video; resolve share links to the public video page first.');
  } else if (['instagram.com', 'www.instagram.com', 'm.instagram.com'].includes(host)) {
    platform = 'instagram';
    if (parts.length !== 2 || !['reel', 'reels'].includes(parts[0]) || !/^[\w-]+$/.test(parts[1] ?? '')) fail('Instagram URL must identify a reel video route.');
    id = parts[1];
    canonicalUrl = `https://www.instagram.com/reel/${id}/`;
  } else fail('Video URL host must be YouTube, TikTok, or Instagram.');
  if (supplied(declaredPlatform) && (typeof declaredPlatform !== 'string' || declaredPlatform.toLowerCase() !== platform)) fail('Declared platform must match the recognized video host.');
  return { platform, id, identity: `${platform}:${id}`, url: canonicalUrl };
}

export function normalizeVideo(input, { now = new Date().toISOString() } = {}) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) fail('Each video must be an object.');
  const canonical = canonicalizeVideoUrl(input.url, input.platform);
  const title = text(input.title, 'title', true);
  const creator = text(input.creator, 'creator', true);
  const description = text(input.description, 'description', true);
  const publishedAt = instant(input.publishedAt, 'publishedAt');
  const observedAt = instant(input.observedAt, 'observedAt');
  const nowMs = Date.parse(instant(now, 'now', false));
  if (publishedAt && Date.parse(publishedAt) > nowMs) fail('Publication is in the future.');
  if (observedAt && Date.parse(observedAt) > nowMs) fail('Observation is in the future.');
  if (publishedAt && observedAt && publishedAt > observedAt) fail('Observation precedes publication.');
  let robloxEvidence = null;
  if (supplied(input.robloxEvidence)) {
    robloxEvidence = { sourceUrl: sourceUrl(input.robloxEvidence.sourceUrl).href, note: text(input.robloxEvidence.note, 'robloxEvidence.note') };
  }
  const format = text(input.format, 'format', true);
  const hook = text(input.hook, 'hook', true);
  if (supplied(input.techniques) && !Array.isArray(input.techniques)) fail('techniques must be an array of text.');
  const techniques = (input.techniques ?? []).map(value => text(value, 'technique'));
  if (supplied(input.observations) && !Array.isArray(input.observations)) fail('observations must be an array.');
  const observations = (input.observations ?? []).map(item => {
    if (!item || !['visual', 'audio', 'metadata'].includes(item.kind)) fail('Observation kind must be visual, audio, or metadata.');
    return { kind: item.kind, note: text(item.note, 'observation.note'), ...(supplied(item.sourceUrl) ? { sourceUrl: sourceUrl(item.sourceUrl).href } : {}) };
  });
  const relevanceText = [title, description].filter(Boolean).join(' ');
  const robloxRelevance = robloxEvidence ? 'manual source evidence' : /\broblox\b/i.test(relevanceText) ? 'explicit Roblox token in source title/description' : null;
  const durationSeconds = metric(input.durationSeconds, 'durationSeconds');
  return {
    ...canonical, title, description, creator, publishedAt, observedAt,
    views: metric(input.views, 'views'), likes: metric(input.likes, 'likes'), comments: metric(input.comments, 'comments'),
    durationSeconds, robloxEvidence, robloxRelevance, format, hook, techniques, observations,
    shortFormEvidence: durationSeconds === null ? 'duration unknown; Shorts unconfirmed' : durationSeconds <= 180 ? '<=180-second candidate; Shorts unconfirmed' : '>180 seconds; outside short-video candidate threshold',
  };
}

export function scoreVideo(video) {
  const missing = ['views', 'publishedAt', 'observedAt'].filter(field => !supplied(video[field]));
  if (missing.length) return { score: null, viewsPerDay: null, ageDays: null, evidence: 'insufficient evidence', missing };
  const ageDays = Math.max(1, (Date.parse(video.observedAt) - Date.parse(video.publishedAt)) / DAY_MS);
  const viewsPerDay = video.views / ageDays;
  return { score: viewsPerDay, viewsPerDay, ageDays, evidence: 'indicative lifetime average', missing: [] };
}

export function groupFormats(videos) {
  const grouped = new Map();
  for (const video of videos) {
    if (!video.format) continue;
    const key = video.format.toLowerCase();
    if (!grouped.has(key)) grouped.set(key, { format: video.format, videos: [], creators: new Set() });
    const group = grouped.get(key);
    group.videos.push(video.identity);
    if (video.creator) group.creators.add(`${video.platform}:${video.creator.toLowerCase()}`);
  }
  return [...grouped.values()].map(group => ({
    format: group.format, videoCount: group.videos.length, creatorCount: group.creators.size,
    creators: [...group.creators].sort(), videoIdentities: group.videos,
    classification: group.videos.length >= 3 && group.creators.size >= 2 ? 'repeated sampled pattern' : 'single/limited observations',
    annotationSource: 'explicitly supplied manual format labels; unverified',
  })).sort((a, b) => b.videoCount - a.videoCount || a.format.localeCompare(b.format));
}

function positiveInteger(value, name, max = 36500) {
  if (!/^\d+$/.test(String(value)) || !Number.isSafeInteger(Number(value)) || Number(value) < 1 || Number(value) > max) fail(`${name} must be an integer from 1 to ${max}.`);
  return Number(value);
}

export function analyzeVideos(input, { now = new Date().toISOString(), days = 30, limit = 10, discovery = null } = {}) {
  now = instant(now, 'now', false);
  days = positiveInteger(days, 'days');
  limit = positiveInteger(limit, 'limit', 10000);
  if (!input || !Array.isArray(input.videos)) fail('Input must be an object with a videos array.');
  const start = new Date(Date.parse(now) - days * DAY_MS).toISOString();
  const exclusions = { total: 0, byReason: {}, details: [] };
  const exclude = (index, reason, detail) => {
    exclusions.total++;
    exclusions.byReason[reason] = (exclusions.byReason[reason] ?? 0) + 1;
    exclusions.details.push({ index, reason, ...(detail ? { detail } : {}) });
  };
  const unique = new Map();
  input.videos.forEach((raw, index) => {
    let video;
    try { video = normalizeVideo(raw, { now }); }
    catch (error) { exclude(index, 'invalid_record', error instanceof SafeError ? error.message : 'Invalid video record.'); return; }
    if (!video.robloxRelevance) { exclude(index, 'no_roblox_evidence'); return; }
    if (video.publishedAt && video.publishedAt < start) { exclude(index, 'outside_publication_window'); return; }
    if (unique.has(video.identity)) {
      // Keep the latest actual observation. Do not merge metrics/annotations from different snapshots.
      const previous = unique.get(video.identity);
      if ((video.observedAt ?? '') > (previous.video.observedAt ?? '')) {
        exclude(previous.index, 'duplicate_identity');
        unique.set(video.identity, { index, video });
      } else exclude(index, 'duplicate_identity');
      return;
    }
    unique.set(video.identity, { index, video });
  });
  const videos = [...unique.values()].map(({ video }) => ({ ...video, windowEvidence: video.publishedAt ? 'within publication window' : 'publication date unknown; window membership unverified', ranking: scoreVideo(video) }));
  videos.sort((a, b) => (b.ranking.score ?? -1) - (a.ranking.score ?? -1) || a.identity.localeCompare(b.identity));
  const rankable = videos.filter(video => video.ranking.score !== null);
  return {
    schemaVersion: 1, analysisAt: now,
    window: { days, publishedFrom: start, publishedThrough: now, unknownPublicationDatesIncluded: true },
    method: { score: 'views / max(1, (observedAt - publishedAt) / 86400000)', minimumAgeDays: 1, deduplication: 'Canonical platform video identity; latest supplied observation wins; ties retain first record.', limit },
    coverage: {
      source: discovery ? 'YouTube Data API v3' : 'imported manual sample', inputCount: input.videos.length,
      includedCount: videos.length, rankedCount: rankable.length, insufficientEvidenceCount: videos.length - rankable.length,
      unknownPublicationDateCount: videos.filter(video => !video.publishedAt).length,
      platforms: PLATFORMS.filter(platform => videos.some(video => video.platform === platform)),
      limits: ['Convenience sample only; no representative or exhaustive platform coverage.', 'Primary URLs must identify actual video routes; resolve TikTok share redirects before import. Instagram requires a reel route because generic post URLs do not establish video media type.', 'Public metrics can be unavailable, delayed, rounded, or measured at different times.', 'Counts and audience sizes differ across platforms; compare within platform and content category before drawing conclusions.'],
      discovery,
    },
    caveats: [...CAVEATS], exclusions, videos,
    ranking: rankable.slice(0, limit).map((video, index) => ({ rank: index + 1, identity: video.identity, url: video.url, title: video.title, creator: video.creator, ...video.ranking })),
    formats: groupFormats(videos),
  };
}

function md(value) { return String(value ?? 'unknown').replace(/[\r\n]+/g, ' ').replace(/([\\`*_{}\[\]()<>|#!])/g, '\\$1'); }
export function renderMarkdown(report) {
  const lines = [
    '# Roblox sample evidence report', '',
    `Analysis: ${report.analysisAt}. Publication window: ${report.window.publishedFrom} through ${report.window.publishedThrough} (${report.window.days} days).`, '',
    `Coverage: ${report.coverage.inputCount} input records; ${report.coverage.includedCount} included; ${report.coverage.rankedCount} rankable; ${report.coverage.insufficientEvidenceCount} with insufficient evidence; ${report.exclusions.total} excluded.`,
    `${report.coverage.unknownPublicationDateCount} included records have unknown publication dates and unverified window membership. Source: ${report.coverage.source}.`, '',
    '## Evidence limits', '', ...report.caveats.map(note => `- ${note}`), ...report.coverage.limits.map(note => `- ${note}`), '',
    `Score: ${report.method.score}. Minimum age: 1 day. ${report.method.deduplication}`, '',
  ];
  if (report.coverage.discovery) lines.push(`Discovery: ${md(JSON.stringify(report.coverage.discovery))}`, '');
  lines.push('## Indicative ranking', '', '| Rank | Video | Creator | Views/day | Age at observation (days) |', '| --- | --- | --- | --- | --- |');
  for (const item of report.ranking) lines.push(`| ${item.rank} | [${md(item.title ?? item.identity)}](${item.url}) | ${md(item.creator)} | ${item.viewsPerDay.toFixed(2)} | ${item.ageDays.toFixed(2)} |`);
  if (!report.ranking.length) lines.push('', 'Insufficient evidence for a ranking.');
  lines.push('', '## Supplied format labels', '');
  if (!report.formats.length) lines.push('No manually supplied format labels.');
  for (const group of report.formats) lines.push(`- ${md(group.format)}: ${group.videoCount} videos, ${group.creatorCount} distinct supplied creator identifiers — ${group.classification}.`);
  lines.push('', '## Included evidence', '');
  for (const video of report.videos) {
    lines.push(`### ${md(video.title ?? video.identity)}`, '', `Source: ${video.url}`, '',
      `Platform: ${video.platform}; creator: ${md(video.creator)}; views: ${video.views ?? 'unknown'}; likes: ${video.likes ?? 'unknown'}; comments: ${video.comments ?? 'unknown'}.`,
      `Published: ${video.publishedAt ?? 'unknown'}; observed: ${video.observedAt ?? 'unknown'}. ${video.windowEvidence}.`,
      `Duration: ${video.durationSeconds ?? 'unknown'} seconds; ${video.shortFormEvidence}.`,
      `Ranking evidence: ${video.ranking.evidence}${video.ranking.missing.length ? `; missing ${video.ranking.missing.join(', ')}` : ''}.`,
      `Roblox relevance: ${video.robloxRelevance}.`);
    if (video.description) lines.push(`Supplied metadata description: ${md(video.description)}`);
    if (video.robloxEvidence) lines.push(`Manual Roblox evidence: ${md(video.robloxEvidence.note)} — ${md(video.robloxEvidence.sourceUrl)}`);
    if (video.format) lines.push(`Manual format label: ${md(video.format)}`);
    if (video.hook) lines.push(`Manual hook annotation (unverified): ${md(video.hook)}`);
    for (const technique of video.techniques) lines.push(`Manual technique annotation (unverified): ${md(technique)}`);
    for (const observation of video.observations) lines.push(`Manual ${observation.kind} observation (unverified): ${md(observation.note)}${observation.sourceUrl ? ` — ${md(observation.sourceUrl)}` : ''}`);
    lines.push('');
  }
  lines.push('## Exclusions', '', 'Indices below are zero-based input array positions.', '');
  if (!report.exclusions.total) lines.push('None.');
  for (const [reason, count] of Object.entries(report.exclusions.byReason)) lines.push(`- ${reason}: ${count}`);
  for (const item of report.exclusions.details) lines.push(`- Record ${item.index}: ${item.reason}${item.detail ? ` — ${md(item.detail)}` : ''}`);
  return `${lines.join('\n')}\n`;
}

export function parseDotEnv(contents) {
  const values = {};
  for (const line of contents.split(/\r?\n/)) {
    const match = line.match(/^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/);
    if (!match) continue;
    let value = match[2];
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) value = value.slice(1, -1);
    else value = value.replace(/\s+#.*$/, '').trim();
    values[match[1]] = value;
  }
  return values;
}

export async function loadYouTubeKey({ env = process.env, cwd = process.cwd() } = {}) {
  if (env.YOUTUBE_API_KEY?.trim()) return env.YOUTUBE_API_KEY.trim();
  try { return parseDotEnv(await readFile(path.join(cwd, '.env'), 'utf8')).YOUTUBE_API_KEY?.trim() || null; }
  catch (error) { if (error.code === 'ENOENT') return null; fail('Unable to read cwd .env for YOUTUBE_API_KEY.'); }
}

export function parseIsoDuration(value) {
  const match = typeof value === 'string' && value.match(/^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$/);
  if (!match || !match.slice(1).some(Boolean)) return null;
  return Number(match[1] ?? 0) * 86400 + Number(match[2] ?? 0) * 3600 + Number(match[3] ?? 0) * 60 + Number(match[4] ?? 0);
}

async function youtubeRequest(endpoint, parameters, { key, fetchImpl, timeoutMs }) {
  const url = new URL(`https://www.googleapis.com/youtube/v3/${endpoint}`);
  for (const [name, value] of Object.entries(parameters)) url.searchParams.set(name, value);
  // Keep credentials out of URLs, exception text, and report provenance.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetchImpl(url, { headers: { 'X-Goog-Api-Key': key }, signal: controller.signal });
    if (!response.ok) fail(`YouTube API request failed (HTTP ${Number.isInteger(response.status) ? response.status : 'unknown'}). Check API access, quota, and key restrictions.`);
    const body = await response.json();
    if (!body || !Array.isArray(body.items) || body.error) fail('YouTube API returned an invalid response.');
    return body;
  } catch (error) {
    if (error instanceof SafeError) throw error;
    fail(controller.signal.aborted ? 'YouTube API request timed out.' : 'YouTube API request failed. Check network connectivity and API configuration.');
  } finally { clearTimeout(timer); }
}

export async function discoverYouTube({ key, query = 'Roblox story shorts', days = 30, limit = 25, now = new Date().toISOString(), fetchImpl = globalThis.fetch, timeoutMs = 15000 } = {}) {
  if (typeof key !== 'string' || !key.trim()) fail('Missing YOUTUBE_API_KEY. Set it in your environment or cwd .env; enable YouTube Data API v3 and allow search.list/videos.list.');
  query = text(query, 'query');
  days = positiveInteger(days, 'days');
  limit = positiveInteger(limit, 'limit', 50);
  now = instant(now, 'now', false);
  const publishedAfter = new Date(Date.parse(now) - days * DAY_MS).toISOString();
  const requestOptions = { key, fetchImpl, timeoutMs };
  const found = await youtubeRequest('search', { part: 'snippet', q: query, type: 'video', videoDuration: 'short', publishedAfter, maxResults: String(limit), order: 'relevance' }, requestOptions);
  const ids = [...new Set(found.items.map(item => item?.id?.videoId).filter(id => typeof id === 'string' && /^[\w-]{11}$/.test(id)))].slice(0, limit);
  const details = ids.length ? await youtubeRequest('videos', { part: 'statistics,contentDetails,snippet', id: ids.join(',') }, requestOptions) : { items: [] };
  const idSet = new Set(ids);
  const videos = details.items.filter(item => idSet.has(item?.id)).map(item => {
    const snippet = item.snippet ?? {};
    const statistics = item.statistics ?? {};
    const publicCount = name => {
      const value = statistics[name];
      if (!supplied(value)) return undefined;
      if (!/^\d+$/.test(String(value)) || !Number.isFinite(Number(value))) return -1; // Validation excludes invalid API metrics.
      return Number(value);
    };
    return {
      url: `https://www.youtube.com/watch?v=${item.id}`, platform: 'youtube', title: snippet.title ?? null, description: snippet.description || null,
      creator: snippet.channelId ?? snippet.channelTitle ?? null, publishedAt: snippet.publishedAt ?? null,
      observedAt: now, views: publicCount('viewCount'), likes: publicCount('likeCount'), comments: publicCount('commentCount'),
      durationSeconds: parseIsoDuration(item.contentDetails?.duration),
    };
  });
  return { videos, discovery: {
    query, requestedLimit: limit, searchResultCount: found.items.length, detailedVideoCount: videos.length,
    publishedAfter, searchPages: 1, maximumSearchResults: 50, durationFilter: 'YouTube videoDuration=short (under four minutes; not proof of Shorts)',
    limits: 'One relevance-ordered search page; no pagination, video download, orientation verification, or actual audio/visual inspection. Unavailable detail records are omitted.',
    missingDetailCount: ids.filter(id => !videos.some(video => video.url.endsWith(`v=${id}`))).length,
  } };
}

function redactSecrets(value, secrets) {
  return secrets.filter(value => typeof value === 'string' && value.length).reduce((result, secret) => result.split(secret).join('[REDACTED]'), value);
}

export async function writeReports(report, directory, { secrets = [] } = {}) {
  await mkdir(directory, { recursive: true });
  const redact = value => redactSecrets(value, secrets);
  const stamp = report.analysisAt.replace(/[:.]/g, '-');
  for (let suffix = 0; suffix < 10000; suffix++) {
    const base = path.join(directory, `roblox-trends-${stamp}${suffix ? `-${suffix}` : ''}`);
    const jsonPath = `${base}.json`, markdownPath = `${base}.md`;
    let jsonHandle, markdownHandle;
    try {
      jsonHandle = await open(jsonPath, 'wx', 0o600);
      markdownHandle = await open(markdownPath, 'wx', 0o600);
    } catch (error) {
      if (jsonHandle) { await jsonHandle.close(); await unlink(jsonPath); }
      if (error.code === 'EEXIST') continue;
      fail('Unable to create report files in the output directory.');
    }
    try {
      await jsonHandle.writeFile(redact(`${JSON.stringify(report, null, 2)}\n`));
      await markdownHandle.writeFile(redact(renderMarkdown(report)));
    } finally { await Promise.all([jsonHandle.close(), markdownHandle.close()]); }
    return { jsonPath, markdownPath };
  }
  fail('Unable to find unused report filenames. Choose another output directory.');
}

export const HELP = `Roblox-only sample evidence analyzer (no production or downloads)

Usage:
  node trends.mjs analyze <input.json> [--days 30] [--out <directory>] [--limit 10]
  node trends.mjs youtube [--query 'Roblox story shorts'] [--days 30] [--limit 25] [--out <directory>]
  node trends.mjs --help

Input: {"videos":[{"url":"https://www.youtube.com/watch?v=abcdefghijk","title":"Roblox story","creator":"channel-id","publishedAt":"2026-12-01T00:00:00Z","observedAt":"2026-12-10T00:00:00Z","views":1000}]}
Optional fields: platform (youtube/tiktok/instagram), likes, comments, durationSeconds,
robloxEvidence: {sourceUrl,note}, format, hook, techniques: [],
observations: [{kind: 'visual'|'audio'|'metadata', note, sourceUrl?}].
Optional description preserves source metadata and can establish Roblox relevance.
Metrics/dates may be missing; supplied invalid values are excluded with reasons.
YouTube needs YOUTUBE_API_KEY in the environment or cwd .env (never printed).
YouTube limit: 1-50; one search.list request and at most one videos.list request.
Default output: cwd/trends, exclusive timestamped JSON + Markdown files.
Report videos can be manually annotated and passed back to analyze unchanged.
TikTok/Instagram are import-only. YouTube API metadata is not playback.
<=180 seconds means candidate only, never confirmed Shorts. Views/day is an
indicative lifetime average, not velocity, retention, acceleration, or virality.
Help and analyze make no network requests. See report caveats for sample limits.
`;

export function parseArgs(args) {
  if (!args.length || args.includes('--help') || args.includes('-h') || args[0] === 'help') return { help: true };
  const command = args[0];
  if (!['analyze', 'youtube'].includes(command)) fail('Unknown command. Use --help.');
  let index = 1;
  const options = { command, days: 30, limit: command === 'youtube' ? 25 : 10, out: 'trends', query: 'Roblox story shorts' };
  if (command === 'analyze') {
    if (!args[index] || args[index].startsWith('--')) fail('analyze requires an input JSON file.');
    options.input = args[index++];
  }
  const seen = new Set();
  while (index < args.length) {
    const flag = args[index++];
    if (!['--days', '--limit', '--out', ...(command === 'youtube' ? ['--query'] : [])].includes(flag) || seen.has(flag)) fail('Unknown or repeated option. Use --help.');
    seen.add(flag);
    const value = args[index++];
    if (!value || value.startsWith('--')) fail('Each option requires a value. Use --help.');
    const name = flag.slice(2);
    options[name] = ['days', 'limit'].includes(name) ? positiveInteger(value, name, name === 'limit' && command === 'youtube' ? 50 : name === 'limit' ? 10000 : 36500) : value;
  }
  return options;
}

export async function main(args = process.argv.slice(2), { cwd = process.cwd(), env = process.env, fetchImpl = globalThis.fetch, stdout = console.log, stderr = console.error, now = new Date().toISOString() } = {}) {
  try {
    const options = parseArgs(args);
    if (options.help) { stdout(HELP); return 0; }
    let input, discovery = null, key = null;
    if (options.command === 'analyze') {
      try { input = JSON.parse(await readFile(path.resolve(cwd, options.input), 'utf8')); }
      catch { fail('Unable to read valid input JSON. Check the input file.'); }
    } else {
      key = await loadYouTubeKey({ cwd, env });
      const found = await discoverYouTube({ ...options, now, key, fetchImpl });
      input = { videos: found.videos };
      discovery = found.discovery;
    }
    const report = analyzeVideos(input, { ...options, now, discovery });
    const secrets = [key, env.YOUTUBE_API_KEY?.trim()];
    const files = await writeReports(report, path.resolve(cwd, options.out), { secrets });
    stdout(`Analyzed ${report.coverage.includedCount} Roblox records; ${report.exclusions.total} excluded; ${report.coverage.insufficientEvidenceCount} with insufficient ranking evidence.`);
    stdout(redactSecrets(`JSON: ${files.jsonPath}\nMarkdown: ${files.markdownPath}`, secrets));
    return 0;
  } catch (error) {
    stderr(error instanceof SafeError ? error.message : 'Analyzer failed. Check input and output access; no upstream error details are displayed.');
    return 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  process.exitCode = await main();
}
