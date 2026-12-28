import { NextRequest, NextResponse } from "next/server";
import { createBackendRequest } from "@/app/api/_lib/backend-request";
import type { RequestBody } from "@/app/api/_lib/backend-types";
import { requireAuth } from "@/app/api/_lib/requireAuth";

// The active lands of one farmer, read from the Farmer Registry's staff API with the sign-in of
// the user. The browser gets the land fields below and nothing else of the farmer.
// POST {farmer_id: "0000000001"} -> 200 {lands: [...]}, else {code}: 400 BAD_FARMER_ID, 401 SIGN_IN,
// 403 NO_ACCESS, 404 FARMER_NOT_FOUND, 409 FARMER_MISMATCH, 502 UNAVAILABLE.

// Register ids of the Farmer Registry (its g2p_register_definitions.sql).
const FARMER_REGISTER = "a1a4d25a-1cd4-4356-abac-985a0b3c6bcd";
const LAND_REGISTER = "493153d5-07ef-4743-8efd-07f4099772b9";

const PAGE_SIZE = 100;
const MAX_PAGES = 20;
const TIMEOUT_MS = 15_000; // for all calls of one request together

const STATUS = { BAD_FARMER_ID: 400, SIGN_IN: 401, NO_ACCESS: 403, FARMER_NOT_FOUND: 404, FARMER_MISMATCH: 409, UNAVAILABLE: 502 } as const;
type Code = keyof typeof STATUS;
type Row = Record<string, unknown>;

class LookupError extends Error {
	readonly code: Code;
	constructor(code: Code, detail = "") {
		super(detail);
		this.code = code;
	}
}

// The only place that decides who asks the Farmer Registry: today the signed-in user. A service
// account would replace this function. X-Session-Id is left out: it belongs to this portal, and
// with it the Farmer Registry could end or renew the user's session here.
function farmerRegistryHeaders(req: NextRequest): Record<string, string> {
	const auth = requireAuth(req);
	if (auth instanceof NextResponse) throw new LookupError("SIGN_IN");
	const csrf = req.cookies.get("X-CSRF-Token")?.value;
	// Set at sign-in like the access token; the Farmer Registry refuses a request without it.
	if (!csrf) throw new LookupError("SIGN_IN");
	const idToken = req.cookies.get("X-ID-Token")?.value;
	return {
		"Content-Type": "application/json",
		accept: "application/json",
		Authorization: `Bearer ${auth.accessToken}`,
		Cookie: [idToken && `X-ID-Token=${idToken}`, `X-CSRF-Token=${csrf}`].filter(Boolean).join("; "),
		"X-CSRF-Token": csrf,
	};
}

// The Farmer Registry answers a missing role, a wrong CSRF token and its own failure to read the
// user's roles all with 403 and G2P-AUT-403; only the message tells them apart. Only a missing
// role, or a record the user's data policy hides, is the user's lack of access.
function refusal(httpStatus: number, code: string, message: string): Code {
	if (httpStatus === 401 || code.startsWith("G2P-AUT-401")) return "SIGN_IN";
	if (code === "REG-ERR-012") return "NO_ACCESS"; // RECORD_ACCESS_DENIED
	if (code === "G2P-AUT-403" && !/csrf|not configured|unable to fetch/i.test(message)) return "NO_ACCESS";
	return "UNAVAILABLE";
}

// All rows of an endpoint. get_section_records answers everything at once, without page numbers.
async function readAll(url: string, headers: Record<string, string>, origin: string, signal: AbortSignal, payload: Row, searchText?: string) {
	const rows: Row[] = [];
	for (let page = 1; page <= MAX_PAGES; page++) {
		const body: RequestBody = {
			pagination_request: { current_page: page, page_size: PAGE_SIZE, search_text: searchText },
			request_payload: payload,
		};
		const response = await fetch(url, {
			method: "POST",
			headers,
			body: JSON.stringify(createBackendRequest(body, origin)),
			cache: "no-store",
			redirect: "error", // the sign-in goes to this address only
			signal,
		});
		const answer = await response.json().catch((error) => {
			if (signal.aborted) throw error;
			return null; // not JSON: judged by its status below
		});
		const header = answer?.response_header;
		if (!response.ok || header?.response_status !== "SUCCESS") {
			const code = String(header?.response_error_code ?? "");
			throw new LookupError(
				refusal(response.status, code, String(header?.response_error_message ?? "")),
				`HTTP ${response.status} ${code}`,
			);
		}
		const found = answer.response_body?.response_payload;
		if (!Array.isArray(found)) throw new LookupError("UNAVAILABLE", "answer without a list");
		rows.push(...found);
		if (page >= (answer.response_body.pagination_response?.number_of_pages ?? 1)) return rows;
	}
	// Part of the rows would look like all of them.
	throw new LookupError("UNAVAILABLE", `more than ${MAX_PAGES} pages`);
}

function value(raw: unknown): string | number | null {
	if (typeof raw === "string") return raw.trim() || null;
	return typeof raw === "number" && Number.isFinite(raw) ? raw : null;
}

// Region, zone, woreda and kebele codes (Master Data level_value_id), as Crop stores them. The
// Farmer Registry keeps the land's lowest unit with the chain above it.
function places(raw: unknown): Record<string, string | number | null> {
	let chain = raw as { hierarchy?: unknown } | null;
	if (typeof raw === "string") {
		try {
			chain = JSON.parse(raw);
		} catch {
			chain = null;
		}
	}
	const units = Array.isArray(chain?.hierarchy) ? (chain.hierarchy as Row[]) : [];
	return Object.fromEntries(units.map((unit) => [String(unit?.level_mnemonic).toLowerCase(), value(unit?.level_value_id)]));
}

function landOf(row: Row) {
	const place = places(row.geo_code_hierarchy_json);
	return {
		record_id: value(row.internal_record_id),
		land_id: value(row.land_id),
		land_area: value(row.area_in_hectare),
		ownership_type: value(row.land_ownership_type),
		soil_fertility_type: value(row.soil_fertility),
		region: place.region ?? null,
		zone: place.zone ?? null,
		woreda: place.woreda ?? null,
		kebele: place.kebele ?? value(row.land_kebele),
		other_kebele: value(row.other_land_kebele),
		latitude: value(row.latitude),
		longitude: value(row.longitude),
		land_use: value(row.current_land_use),
	};
}

async function farmerLands(req: NextRequest) {
	const headers = farmerRegistryHeaders(req);

	const body = await req.json().catch(() => null);
	// The Farmer Registry's Farmer ID is FR- and 10 digits; the digits alone are enough here.
	const digits = typeof body?.farmer_id === "string" ? /^(?:FR-)?([0-9]{10})$/i.exec(body.farmer_id.trim())?.[1] : undefined;
	const fan = typeof body?.fan === "string" ? /^[0-9]{16}$/.test(body.fan) ? body.fan : undefined : undefined;
	if (body?.farmer_id !== undefined && !digits) throw new LookupError("BAD_FARMER_ID");
	if (!digits && !fan) throw new LookupError("BAD_FARMER_ID");
	const farmerId = digits ? `FR-${digits}` : undefined;

	const address = (process.env.FARMER_STAFF_API_URL ?? "").trim().replace(/\/+$/, "");
	if (!address) throw new LookupError("UNAVAILABLE", "FARMER_STAFF_API_URL is not set");

	const h = req.headers;
	const origin = h.get("origin") || `${h.get("x-forwarded-proto") || "https"}://${h.get("x-forwarded-host") || h.get("host")}`;
	const signal = AbortSignal.timeout(TIMEOUT_MS);

	// Finds active farmers only, by a part of their search text: so compare the whole Farmer ID.
	const search = `${address}/register-data/search_in_a_register`;
	const farmers = await readAll(search, headers, origin, signal, { register_id: FARMER_REGISTER }, farmerId ?? fanSearchText(fan!));
	let matches: Set<string>;
	if (farmerId) {
		matches = new Set<string>(farmers.flatMap((row) => row?.functional_record_id === farmerId && typeof row.internal_record_id === "string" ? [row.internal_record_id] : []));
		let searchFanToo = matches.size === 0;
		if (matches.size === 1 && fan) {
			const [record] = farmers.filter((row) => matches.has(String(row.internal_record_id)));
			const foundFan = typeof record?.foundational_id === "string" ? record.foundational_id.replace(/\s+/g, "") : "";
			if (foundFan && foundFan !== fan) throw new LookupError("FARMER_MISMATCH");
			searchFanToo = !foundFan;
		}
		if (searchFanToo && fan) {
			const byFan = await readAll(search, headers, origin, signal, { register_id: FARMER_REGISTER }, fanSearchText(fan));
			const owners = byFan.filter((row) => typeof row?.foundational_id === "string" && row.foundational_id.replace(/\s+/g, "") === fan);
			if (owners.length === 1 && typeof owners[0]?.functional_record_id === "string" && owners[0].functional_record_id !== farmerId) {
				throw new LookupError("FARMER_MISMATCH");
			}
		}
	} else {
		if (farmers.length && farmers.every((row) => !Object.hasOwn(row, "foundational_id"))) throw new LookupError("UNAVAILABLE");
		matches = new Set<string>(farmers.flatMap((row) => typeof row?.foundational_id === "string" && row.foundational_id.replace(/\s+/g, "") === fan && typeof row.internal_record_id === "string" ? [row.internal_record_id] : []));
	}
	const [recordId] = matches;
	if (matches.size !== 1 || !recordId) throw new LookupError("FARMER_NOT_FOUND");

	const rows = await readAll(`${address}/register-data/get_section_records`, headers, origin, signal, {
		subject_register_id: FARMER_REGISTER,
		subject_record_id: recordId,
		section_register_id: LAND_REGISTER,
	});
	return rows.filter((row) => row?.record_status === "ACTIVE").map(landOf);
}

function fanSearchText(fan: string): string {
	return fan;
}

export async function POST(req: NextRequest) {
	const noStore = { "Cache-Control": "no-store" };
	try {
		return NextResponse.json({ lands: await farmerLands(req) }, { status: 200, headers: noStore });
	} catch (error) {
		const code = error instanceof LookupError ? error.code : "UNAVAILABLE";
		if (code === "UNAVAILABLE") {
			// Never the request, its headers or the answer: they hold the sign-in and personal data.
			console.error("Farmer Registry land look-up failed:", error instanceof LookupError ? error.message : (error as Error)?.name);
		}
		return NextResponse.json({ code }, { status: STATUS[code], headers: noStore });
	}
}
