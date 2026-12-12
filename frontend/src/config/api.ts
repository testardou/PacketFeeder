/**
 * API Configuration
 * Centralized configuration for API endpoints
 */

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

export const API_CONFIG = {
  BASE_URL: API_URL,
  API_BASE: `${API_URL}/api`,
  SOCKET_URL: `${API_URL}/realtime`,
} as const;

const DATASET_PREFIX = "pcaps/techniques/";

/**
 * URL REST d'un PCAP, selon son origine :
 * - fichier uploadé  "capture.pcap"                  → /api/pcaps/capture.pcap
 * - dataset MITRE    "pcaps/techniques/t1003/x.pcap" → /api/mitre/techniques/t1003/pcaps/x.pcap
 * encodeURIComponent protège les caractères spéciaux du nom (espace, #, ?...).
 */
export function pcapUrl(file: string): string {
  if (file.startsWith(DATASET_PREFIX)) {
    // "pcaps/techniques/t1003/x.pcap" → "t1003/x.pcap" → ["t1003", "x.pcap"]
    const [techniqueId, name] = file.slice(DATASET_PREFIX.length).split("/");
    return `${API_CONFIG.API_BASE}/mitre/techniques/${encodeURIComponent(techniqueId)}/pcaps/${encodeURIComponent(name)}`;
  }
  return `${API_CONFIG.API_BASE}/pcaps/${encodeURIComponent(file)}`;
}
