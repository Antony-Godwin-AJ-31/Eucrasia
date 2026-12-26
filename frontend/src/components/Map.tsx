"use client";

import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix for default marker icon in Next.js
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

interface MapProps {
  partnerLocation?: { lat: number, lng: number };
  pharmacyLocation?: { lat: number, lng: number };
}

export default function Map({ partnerLocation, pharmacyLocation }: MapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const markersRef = useRef<L.Marker[]>([]);
  const lineRef = useRef<L.Polyline | null>(null);

  useEffect(() => {
    if (!mapRef.current) return;

    if (!mapInstanceRef.current) {
      mapInstanceRef.current = L.map(mapRef.current).setView([0, 0], 2);
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors'
      }).addTo(mapInstanceRef.current);
    }

    const map = mapInstanceRef.current;
    
    // Clear old markers
    markersRef.current.forEach(m => m.remove());
    markersRef.current = [];
    if (lineRef.current) lineRef.current.remove();

    const points: L.LatLngExpression[] = [];

    if (partnerLocation?.lat && partnerLocation?.lng) {
      const pt: L.LatLngExpression = [partnerLocation.lat, partnerLocation.lng];
      points.push(pt);
      const m = L.marker(pt, { 
        icon: L.icon({
          iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-blue.png',
          shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
          iconSize: [25, 41],
          iconAnchor: [12, 41]
        })
      }).addTo(map).bindPopup("You");
      markersRef.current.push(m);
    }

    if (pharmacyLocation?.lat && pharmacyLocation?.lng) {
      const pt: L.LatLngExpression = [pharmacyLocation.lat, pharmacyLocation.lng];
      points.push(pt);
      const m = L.marker(pt, { 
        icon: L.icon({
          iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
          shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
          iconSize: [25, 41],
          iconAnchor: [12, 41]
        })
      }).addTo(map).bindPopup("Pharmacy");
      markersRef.current.push(m);
    }

    if (points.length > 0) {
      const bounds = L.latLngBounds(points);
      if (points.length === 1) {
        map.setView(points[0], 14);
      } else {
        map.fitBounds(bounds, { padding: [50, 50] });
        lineRef.current = L.polyline(points, { color: 'blue', dashArray: '5, 10' }).addTo(map);
      }
    }

  }, [partnerLocation, pharmacyLocation]);

  return <div ref={mapRef} className="w-full h-full rounded-xl z-0" style={{ minHeight: '300px' }} />;
}
