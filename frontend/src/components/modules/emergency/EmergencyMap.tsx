"use client";

import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { HealthcareFacility } from '@/lib/api/discovery';

interface EmergencyMapProps {
  centerLat: number;
  centerLng: number;
  radiusKm: number;
  centerLabel?: string;
  hospitals: HealthcareFacility[];
  selectedFacilityId: string | null;
  onSelectFacility: (facility: HealthcareFacility) => void;
}

export default function EmergencyMap({
  centerLat,
  centerLng,
  radiusKm,
  centerLabel = 'Your Location',
  hospitals,
  selectedFacilityId,
  onSelectFacility,
}: EmergencyMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const markerMapRef = useRef<Map<string, L.CircleMarker>>(new Map());

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [centerLat, centerLng],
      zoom: 13,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();
    markerMapRef.current.clear();

    // Search radius boundary
    L.circle([centerLat, centerLng], {
      radius: radiusKm * 1000,
      color: '#0F766E',
      weight: 1.5,
      opacity: 0.5,
      fillColor: '#0F766E',
      fillOpacity: 0.06,
    }).addTo(group);

    // Origin marker
    L.circleMarker([centerLat, centerLng], {
      radius: 9,
      color: '#FFFFFF',
      weight: 3,
      fillColor: '#1D4ED8',
      fillOpacity: 1,
    })
      .addTo(group)
      .bindPopup(`<strong>${centerLabel}</strong>`);

    const bounds = L.latLngBounds([[centerLat, centerLng]]);

    hospitals.forEach((h) => {
      if (h.lat == null || h.lng == null) return;
      const isSelected = h.id === selectedFacilityId;
      const ftype = (h.facility_type || 'hospital').toLowerCase();
      const color = isSelected
        ? '#0F172A'
        : ftype === 'doctor'
          ? '#2563EB'
          : h.emergency_capable || ftype === 'hospital'
            ? '#DC2626'
            : '#0F4C3A';
      const marker = L.circleMarker([h.lat, h.lng], {
        radius: isSelected ? 10 : 7,
        color: '#FFFFFF',
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      }).addTo(group);

      const typeLabel =
        ftype === 'pharmacy'
          ? 'Pharmacy'
          : ftype === 'doctor'
            ? 'Doctor'
            : ftype === 'clinic'
              ? 'Clinic'
              : 'Hospital';

      marker.bindPopup(
        `<div style="min-width:180px">
          <strong style="font-size:13px">${h.name}</strong><br/>
          <span style="font-size:10px;text-transform:uppercase;color:#0F4C3A;font-weight:bold">${typeLabel}</span><br/>
          <span style="font-size:11px;color:#475569">${h.distance_km} km (${h.distance_type === 'road' ? `${h.drive_time_mins ?? '?'} min road` : 'approx'})</span><br/>
          ${h.contact_number ? `<span style="font-size:11px;color:#0F766E">${h.contact_number}</span>` : ''}
        </div>`
      );
      marker.on('click', () => onSelectFacility(h));
      markerMapRef.current.set(h.id, marker);
      bounds.extend([h.lat, h.lng]);
    });

    if (hospitals.some((h) => h.lat != null && h.lng != null)) {
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 14 });
    } else {
      map.setView([centerLat, centerLng], 13);
    }
  }, [centerLat, centerLng, radiusKm, centerLabel, hospitals, selectedFacilityId]);

  useEffect(() => {
    if (!selectedFacilityId || !mapRef.current) return;
    const target = hospitals.find((h) => h.id === selectedFacilityId);
    if (target && target.lat != null && target.lng != null) {
      mapRef.current.panTo([target.lat, target.lng], { animate: true });
      const marker = markerMapRef.current.get(selectedFacilityId);
      marker?.openPopup();
    }
  }, [selectedFacilityId]);

  return (
    <div
      ref={containerRef}
      className="w-full h-full min-h-[380px] rounded-xl overflow-hidden border border-slate-200 z-0"
    />
  );
}
