/**
 * WGS84 <-> GCJ-02 coordinate transformation for China maps.
 *
 * Backend stores WGS84 (PostGIS SRID 4326).
 * Gaode Maps SDK uses GCJ-02 (China offset standard).
 * Convert WGS84->GCJ-02 for display, GCJ-02->WGS84 for backend storage.
 */

const PI = Math.PI;
const A = 6378245.0; // Long semi-axis
const EE = 0.00669342162296594323; // Eccentricity squared

/**
 * Check if coordinates are within China's boundary (rough approximation).
 */
function isInChina(lat: number, lng: number): boolean {
  return (
    lng >= 72.004 && lng <= 137.8347 &&
    lat >= 0.8293 && lat <= 55.8271
  );
}

/**
 * Transform latitude for GCJ-02 conversion.
 */
function transformLat(x: number, y: number): number {
  let ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * Math.sqrt(Math.abs(x));
  ret += (20.0 * Math.sin(6.0 * x * PI) + 20.0 * Math.sin(2.0 * x * PI)) * 2.0 / 3.0;
  ret += (20.0 * Math.sin(y * PI) + 40.0 * Math.sin(y / 3.0 * PI)) * 2.0 / 3.0;
  ret += (160.0 * Math.sin(y / 12.0 * PI) + 320 * Math.sin(y * PI / 30.0)) * 2.0 / 3.0;
  return ret;
}

/**
 * Transform longitude for GCJ-02 conversion.
 */
function transformLng(x: number, y: number): number {
  let ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * Math.sqrt(Math.abs(x));
  ret += (20.0 * Math.sin(6.0 * x * PI) + 20.0 * Math.sin(2.0 * x * PI)) * 2.0 / 3.0;
  ret += (20.0 * Math.sin(x * PI) + 40.0 * Math.sin(x / 3.0 * PI)) * 2.0 / 3.0;
  ret += (150.0 * Math.sin(x / 12.0 * PI) + 300.0 * Math.sin(x / 30.0 * PI)) * 2.0 / 3.0;
  return ret;
}

/**
 * Convert WGS84 coordinates to GCJ-02 (China offset).
 * Used when displaying backend capsule locations on Gaode Maps.
 *
 * @param wgsLat - WGS84 latitude
 * @param wgsLng - WGS84 longitude
 * @returns GCJ-02 coordinates {lat, lng}
 */
export function wgs84ToGcj02(wgsLat: number, wgsLng: number): { lat: number; lng: number } {
  if (!isInChina(wgsLat, wgsLng)) {
    return { lat: wgsLat, lng: wgsLng }; // No offset outside China
  }

  let dLat = transformLat(wgsLng - 105.0, wgsLat - 35.0);
  let dLng = transformLng(wgsLng - 105.0, wgsLat - 35.0);
  const radLat = wgsLat / 180.0 * PI;
  let magic = Math.sin(radLat);
  magic = 1 - EE * magic * magic;
  const sqrtMagic = Math.sqrt(magic);
  dLat = (dLat * 180.0) / ((A * (1 - EE)) / (magic * sqrtMagic) * PI);
  dLng = (dLng * 180.0) / (A / sqrtMagic * Math.cos(radLat) * PI);

  return {
    lat: wgsLat + dLat,
    lng: wgsLng + dLng,
  };
}

/**
 * Convert GCJ-02 coordinates to WGS84.
 * Used when user creates capsule location (from Gaode Maps) for backend storage.
 *
 * @param gcjLat - GCJ-02 latitude
 * @param gcjLng - GCJ-02 longitude
 * @returns WGS84 coordinates {lat, lng}
 */
export function gcj02ToWgs84(gcjLat: number, gcjLng: number): { lat: number; lng: number } {
  if (!isInChina(gcjLat, gcjLng)) {
    return { lat: gcjLat, lng: gcjLng }; // No offset outside China
  }

  let dLat = transformLat(gcjLng - 105.0, gcjLat - 35.0);
  let dLng = transformLng(gcjLng - 105.0, gcjLat - 35.0);
  const radLat = gcjLat / 180.0 * PI;
  let magic = Math.sin(radLat);
  magic = 1 - EE * magic * magic;
  const sqrtMagic = Math.sqrt(magic);
  dLat = (dLat * 180.0) / ((A * (1 - EE)) / (magic * sqrtMagic) * PI);
  dLng = (dLng * 180.0) / (A / sqrtMagic * Math.cos(radLat) * PI);

  return {
    lat: gcjLat - dLat,
    lng: gcjLng - dLng,
  };
}
