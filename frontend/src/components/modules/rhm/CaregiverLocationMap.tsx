'use client';

import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

interface CaregiverLocationMapProps {
  latitude: number;
  longitude: number;
  label?: string;
}

export default function CaregiverLocationMap({
  latitude,
  longitude,
  label = 'Patient Last Known Location',
}: CaregiverLocationMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markerRef = useRef<L.CircleMarker | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    if (!mapRef.current) {
      const map = L.map(containerRef.current).setView([latitude, longitude], 15);
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
      }).addTo(map);
      const marker = L.circleMarker([latitude, longitude], {
        radius: 10,
        color: '#0f766e',
        weight: 3,
        fillColor: '#14b8a6',
        fillOpacity: 0.7,
      })
        .addTo(map)
        .bindPopup(label)
        .openPopup();
      mapRef.current = map;
      markerRef.current = marker;
    } else {
      mapRef.current.setView([latitude, longitude], 15);
      if (markerRef.current) {
        markerRef.current.setLatLng([latitude, longitude]).setPopupContent(label);
      }
    }
  }, [latitude, longitude, label]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        markerRef.current = null;
      }
    };
  }, []);

  return <div ref={containerRef} className="w-full h-56 rounded-xl border border-slate-200 z-0" />;
}
