/*
 * nidaa_map.js — خريطة نظام نداء تعمل بدون إنترنت
 * الخلفية مرسومة من ملف محلي (static/geo/sudan_region.json) مأخوذ من Natural Earth:
 * حدود السودان والدول المجاورة + نهر النيل والبحيرات + أسماء المدن الرئيسية.
 * لو في إنترنت يمكن التبديل لخريطة OpenStreetMap من زر الطبقات أعلى الخريطة.
 */
(function (window) {
  'use strict';

  var CITIES = [
    ['الخرطوم', 15.50, 32.56, true], ['بورتسودان', 19.61, 37.22, true],
    ['كسلا', 15.45, 36.40, true], ['ود مدني', 14.40, 33.51, true], ['سنار', 13.55, 33.63, false],
    ['القضارف', 14.03, 35.38, true], ['عطبرة', 17.70, 33.98, true], ['شندي', 16.69, 33.43, false],
    ['الفاشر', 13.63, 25.35, true], ['نيالا', 12.05, 24.88, true], ['الجنينة', 13.45, 22.44, true],
    ['الأبيض', 13.18, 30.22, true], ['كوستي', 13.16, 32.66, false], ['الدمازين', 11.79, 34.36, true],
    ['بابنوسة', 11.33, 27.80, false], ['الدلنج', 12.05, 29.65, false], ['كادوقلي', 11.01, 29.72, true],
    ['مروي', 18.47, 31.82, false], ['دنقلا', 19.17, 30.48, true], ['النهود', 12.70, 28.43, false]
  ];

  var SEVERITY_COLORS = { urgent: '#e63946', medium: '#f4a261', low: '#2a9d5c', unknown: '#7a7a7a' };

  function severityKey(sev) {
    sev = String(sev || '');
    if (sev.indexOf('عاجلة') !== -1) return 'urgent';
    if (sev.indexOf('متوسطة') !== -1) return 'medium';
    if (sev.indexOf('منخفضة') !== -1) return 'low';
    return 'unknown';
  }

  var geoCache = null;
  function loadGeo() {
    if (!geoCache) {
      geoCache = fetch('/static/geo/sudan_region.json').then(function (r) { return r.json(); });
    }
    return geoCache;
  }

  /**
   * ينشئ خريطة Leaflet بخلفية محلية.
   * options: { zoom, center, labels (true/false), onReady(map) }
   */
  function create(elementId, options) {
    options = options || {};
    var map = L.map(elementId, {
      zoomControl: true,
      attributionControl: true,
      minZoom: 4,
      maxZoom: 13,
      zoomSnap: 0.5,
      preferCanvas: false
    }).setView(options.center || [15.5, 30.5], options.zoom || 5.5);

    map.getContainer().style.background = '#cfe3f2';
    map.attributionControl.setPrefix(false);
    map.attributionControl.addAttribution('حدود: Natural Earth');

    var offlineBase = L.layerGroup().addTo(map);
    var onlineBase = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; OpenStreetMap'
    });

    L.control.layers({
      'خريطة محلية (بدون إنترنت)': offlineBase,
      'OpenStreetMap (يحتاج إنترنت)': onlineBase
    }, null, { position: 'topleft' }).addTo(map);

    map.on('baselayerchange', function (e) {
      map.getContainer().style.background = (e.layer === onlineBase) ? '#ddd' : '#cfe3f2';
    });

    loadGeo().then(function (geo) {
      L.geoJSON(geo.countries, {
        interactive: false,
        style: function (f) {
          var isSudan = f.properties && f.properties.id === 'SDN';
          return {
            color: isSudan ? '#0f2a52' : '#9aa7b4',
            weight: isSudan ? 2 : 1,
            fillColor: isSudan ? '#fffaf0' : '#eef1f4',
            fillOpacity: 1
          };
        }
      }).addTo(offlineBase);
      L.geoJSON(geo.lakes, {
        interactive: false,
        style: { color: '#6aa6d6', weight: 1, fillColor: '#9cc8ea', fillOpacity: 1 }
      }).addTo(offlineBase);
      L.geoJSON(geo.rivers, {
        interactive: false,
        style: { color: '#4f95d0', weight: 1.6, opacity: 0.9 }
      }).addTo(offlineBase);

      if (options.labels !== false) {
        CITIES.forEach(function (c) {
          L.circleMarker([c[1], c[2]], {
            radius: c[3] ? 3 : 2, color: '#0f2a52', weight: 1, fillColor: '#0f2a52', fillOpacity: 1, interactive: false
          }).addTo(offlineBase);
          L.tooltip({
            permanent: true, direction: 'top', offset: [0, -3], className: 'nidaa-city-label' + (c[3] ? '' : ' minor')
          }).setLatLng([c[1], c[2]]).setContent(c[0]).addTo(offlineBase);
        });
      }
      offlineBase.eachLayer(function (l) { if (l.bringToBack) l.bringToBack(); });
      if (typeof options.onReady === 'function') options.onReady(map);
    }).catch(function (e) { console.log('تعذر تحميل حدود الخريطة', e); });

    return map;
  }

  /** دبوس ملون حسب الخطورة */
  function reportMarker(lat, lng, severity, extra) {
    var key = severityKey(severity);
    var isUrgent = key === 'urgent';
    return L.circleMarker([lat, lng], Object.assign({
      radius: isUrgent ? 10 : 8,
      color: '#ffffff',
      weight: 2,
      fillColor: SEVERITY_COLORS[key],
      fillOpacity: 0.95,
      className: isUrgent ? 'nidaa-pulse' : ''
    }, extra || {}));
  }

  /** دبوس "تم اختياره" عند تحديد الموقع يدوياً */
  function pickIcon() {
    return L.divIcon({
      className: 'nidaa-pick-icon',
      html: '<div style="font-size:30px;line-height:30px;text-align:center">📍</div>',
      iconSize: [30, 30],
      iconAnchor: [15, 29]
    });
  }

  /** ينشر النقاط التي لها نفس الإحداثيات (مثلاً كل بلاغات الخرطوم) حتى لا تختفي فوق بعض */
  function spread(reports) {
    var seen = {};
    return reports.map(function (r) {
      var lat = Number(r.latitude), lng = Number(r.longitude);
      var k = lat.toFixed(3) + ',' + lng.toFixed(3);
      var n = seen[k] = (seen[k] || 0) + 1;
      if (n > 1) {
        var ang = n * 2.4, rad = 0.05 * Math.sqrt(n);
        lat += Math.sin(ang) * rad; lng += Math.cos(ang) * rad;
      }
      return { r: r, lat: lat, lng: lng };
    });
  }

  // أنماط مشتركة
  var css = document.createElement('style');
  css.textContent =
    '.nidaa-city-label{background:transparent;border:none;box-shadow:none;color:#0f2a52;font-weight:bold;font-size:12px;padding:0;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}' +
    '.nidaa-city-label.minor{font-size:10px;font-weight:normal;color:#334}' +
    '.nidaa-city-label:before{display:none}' +
    '.nidaa-pick-icon{background:none;border:none}' +
    '@keyframes nidaaPulse{0%{stroke-width:2;stroke-opacity:1}70%{stroke-width:14;stroke-opacity:0}100%{stroke-width:2;stroke-opacity:0}}' +
    '.nidaa-pulse{animation:nidaaPulse 1.8s ease-out infinite;stroke:#e63946}' +
    '.leaflet-container{font-family:inherit}' +
    /* إصلاح تموضع العناصر في الصفحات العربية (dir=rtl) */
    '.leaflet-pane,.leaflet-marker-icon,.leaflet-tooltip{direction:ltr}' +
    '.leaflet-tooltip,.leaflet-popup-content{direction:rtl;text-align:right}';
  document.head.appendChild(css);

  window.NidaaMap = {
    create: create,
    reportMarker: reportMarker,
    pickIcon: pickIcon,
    spread: spread,
    severityKey: severityKey,
    COLORS: SEVERITY_COLORS
  };
})(window);
