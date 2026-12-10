/**
 * Zebra Browser Print client.
 *
 * Zebra Browser Print is a small desktop agent that exposes a local HTTPS API (default https://localhost:9101).
 *
 * Each workstation needs:
 *   1. Zebra Browser Print installed and running.
 *   2. https://localhost:9101 opened once so the self-signed certificate is trusted.
 *   3. This site's origin allowed in the agent settings.
 *   4. You may set localStorage key "zebraPrintBaseUrl" to the agent's base URL if it's not the default.
 */
import i18n from "../locales/i18n";

const DEFAULT_BASE_URL = "https://localhost:9101";
const SDK_PATHS = ["/browserprint.js", "/BrowserPrint.js"];
const CALL_TIMEOUT_MS = 8000;

export interface ZebraPrinter {
  name: string;
  uid: string;
  model?: string;
  connection?: string;
  deviceType?: string;
  send?: (
    data: string,
    onSuccess: () => void,
    onError: (err: unknown) => void,
  ) => void;
}

export interface ZebraPrinterTarget {
  name?: string | null;
  uid?: string | null;
}

export type ZebraPrintErrorCode =
  | "unavailable"
  | "timeout"
  | "no_printers"
  | "not_configured"
  | "not_found"
  | "empty_payload"
  | "send_failed";

export class ZebraPrintError extends Error {
  readonly code: ZebraPrintErrorCode;

  constructor(code: ZebraPrintErrorCode, message: string) {
    super(message);
    this.name = "ZebraPrintError";
    this.code = code;
  }
}

const t = (key: string, params: Record<string, unknown> = {}): string =>
  i18n.global.t(key, params);

function baseUrl(): string {
  try {
    return (localStorage.getItem("zebraPrintBaseUrl") || DEFAULT_BASE_URL).replace(/\/+$/, "");
  } catch {
    return DEFAULT_BASE_URL;
  }
}

function agent(): any {
  return (window as any).BrowserPrint;
}

export function hasBrowserPrint(): boolean {
  return typeof agent()?.getLocalDevices === "function";
}

let sdkPromise: Promise<void> | null = null;

function loadScript(src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const el = document.createElement("script");
    el.src = src;
    el.async = true;
    el.onload = () => resolve();
    el.onerror = () => {
      el.remove();
      reject(new Error(src));
    };
    document.head.appendChild(el);
  });
}

/** Loads the agent SDK script, tolerating the different file names it ships with. */
export async function ensureBrowserPrint(): Promise<void> {
  if (hasBrowserPrint()) return;
  if (!sdkPromise) {
    sdkPromise = (async () => {
      for (const path of SDK_PATHS) {
        try {
          await loadScript(baseUrl() + path);
        } catch {
          continue;
        }
        if (hasBrowserPrint()) return;
      }
      throw new ZebraPrintError("unavailable", t("browser_print_unavailable"));
    })().finally(() => {
      // Allow a retry on the next call (e.g. after the user starts the agent).
      sdkPromise = null;
    });
  }
  return sdkPromise;
}

function withTimeout<T>(promise: Promise<T>): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new ZebraPrintError("timeout", t("browser_print_timeout"))),
      CALL_TIMEOUT_MS,
    );
    promise.then(
      (value) => {
        clearTimeout(timer);
        resolve(value);
      },
      (err) => {
        clearTimeout(timer);
        reject(err);
      },
    );
  });
}

function normaliseDevice(device: any): ZebraPrinter {
  return {
    name: String(device?.name ?? ""),
    uid: String(device?.uid ?? ""),
    model: device?.model ? String(device.model) : undefined,
    connection: device?.connection ? String(device.connection) : undefined,
    deviceType: device?.deviceType ? String(device.deviceType) : undefined,
    send:
      typeof device?.send === "function"
        ? device.send.bind(device)
        : undefined,
  };
}

export async function getPrinters(): Promise<ZebraPrinter[]> {
  await ensureBrowserPrint();
  const bp = agent();
  return withTimeout(
    new Promise<ZebraPrinter[]>((resolve, reject) => {
      try {
        bp.getLocalDevices(
          (devices: any[]) => resolve((devices || []).map(normaliseDevice)),
          () => reject(new ZebraPrintError("unavailable", t("browser_print_unavailable"))),
          "printer",
        );
      } catch {
        reject(new ZebraPrintError("unavailable", t("browser_print_unavailable")));
      }
    }),
  );
}

export async function resolvePrinter(
  target: ZebraPrinterTarget,
  printers?: ZebraPrinter[],
): Promise<ZebraPrinter> {
  const name = (target.name || "").trim();
  const uid = (target.uid || "").trim();
  if (!name && !uid) {
    throw new ZebraPrintError("not_configured", t("printer_not_configured"));
  }

  const available = printers ?? (await getPrinters());
  if (available.length === 0) {
    throw new ZebraPrintError("no_printers", t("no_zebra_printers"));
  }

  if (name) {
    const exact = available.find((p) => p.name === name);
    if (exact) return exact;
    const loose = available.find(
      (p) => p.name.toLowerCase() === name.toLowerCase(),
    );
    if (loose) return loose;
  }
  if (uid) {
    const byUid = available.find((p) => p.uid === uid);
    if (byUid) return byUid;
  }

  throw new ZebraPrintError(
    "not_found",
    t("printer_not_found", { printer: name || uid }),
  );
}

export async function sendZpl(
  zpl: string,
  printer: ZebraPrinter,
): Promise<void> {
  const payload = (zpl || "").trim();
  if (!payload) {
    throw new ZebraPrintError("empty_payload", t("zpl_empty"));
  }
  if (typeof printer.send !== "function") {
    throw new ZebraPrintError("not_found", t("printer_not_found", { printer: printer.name }));
  }

  return withTimeout(
    new Promise<void>((resolve, reject) => {
      try {
        printer.send!(payload, () => resolve(), (err: unknown) => {
          const reason =
            typeof err === "string"
              ? err
              : (err as any)?.message ?? (err ? String(err) : "");
          reject(
            new ZebraPrintError(
              "send_failed",
              reason
                ? t("printer_send_failed_with_reason", { reason })
                : t("printer_send_failed"),
            ),
          );
        });
      } catch (err) {
        reject(
          new ZebraPrintError(
            "send_failed",
            t("printer_send_failed_with_reason", {
              reason: String((err as Error)?.message || err),
            }),
          ),
        );
      }
    }),
  );
}

export async function printZpl(
  zplStrings: string[],
  target: ZebraPrinterTarget,
): Promise<ZebraPrinter> {
  const payload = (zplStrings || [])
    .map((zpl) => (zpl || "").trim())
    .filter(Boolean)
    .join("\n");
  if (!payload) {
    throw new ZebraPrintError("empty_payload", t("zpl_empty"));
  }

  const printer = await resolvePrinter(target);
  await sendZpl(payload, printer);
  return printer;
}
