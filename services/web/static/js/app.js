/**
 * UNESCO World Heritage Explorer - Lógica Frontend
 * Controla: Mapa Leaflet (capas 100% libres sin API key), filtros interactivos,
 * panel lateral con desplazamiento continuo, slider doble con inputs editables y rutas.
 */

document.addEventListener('DOMContentLoaded', () => {
    // Función de limpieza de etiquetas HTML para títulos de sitios
    function cleanHtml(str) {
        if (!str) return '';
        const temp = document.createElement('div');
        temp.innerHTML = str;
        const decoded = temp.textContent || temp.innerText || '';
        return decoded.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
    }

    // Estado global de la aplicación
    const state = {
        sites: [],
        filteredSites: [],
        categories: '',
        dangerOnly: false,
        country: '',
        region: '',
        yearMin: 1978,
        yearMax: 2021,
        searchQuery: '',
        sortCriteria: 'year-asc',
        visibleLimit: 200,
        selectedSite: null,
        itineraryRouteLayer: null
    };

    // 1. Inicializar Mapa Leaflet con Capas 100% Libres (sin API Key)
    const map = L.map('map', {
        center: [25, 10],
        zoom: 3,
        minZoom: 2,
        maxBounds: [[-85, -180], [85, 180]]
    });

    // Cache local de imágenes para evitar llamadas repetidas
    const siteImagesCache = new Map();

    async function fetchSiteImages(siteId) {
        if (siteImagesCache.has(siteId)) {
            return siteImagesCache.get(siteId);
        }
        try {
            const res = await fetch(`/api/sites/${siteId}/images`);
            if (res.ok) {
                const data = await res.json();
                siteImagesCache.set(siteId, data);
                return data;
            }
        } catch (e) {
            console.warn('Error al obtener imágenes para sitio', siteId, e);
        }
        return { lead: null, gallery: [] };
    }

    // Lazy loader para las miniaturas de la lista
    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(async (entry) => {
            if (entry.isIntersecting) {
                const thumbBox = entry.target;
                observer.unobserve(thumbBox);
                const siteId = parseInt(thumbBox.getAttribute('data-site-id'));
                const imgEl = thumbBox.querySelector('.site-card-thumb-img');
                const fallbackEl = thumbBox.querySelector('.site-card-thumb-fallback');
                
                const imgs = await fetchSiteImages(siteId);
                if (imgs && imgs.lead) {
                    imgEl.src = imgs.lead;
                    imgEl.onload = () => {
                        imgEl.classList.remove('hidden');
                        if (fallbackEl) fallbackEl.classList.add('hidden');
                    };
                }
            }
        });
    }, { root: document.querySelector('.tab-pane'), rootMargin: '100px' });

    // Capas oficiales de Google Maps (sin necesidad de API Key)
    const baseMaps = {
        "🗺️ Google Maps (Calles)": L.tileLayer('https://{s}.google.com/vt/lyrs=m&x={x}&y={y}&z={z}', {
            maxZoom: 20,
            subdomains: ['mt0', 'mt1', 'mt2', 'mt3'],
            attribution: '&copy; Google Maps'
        }),
        "🛰️ Google Maps Satélite (Híbrido)": L.tileLayer('https://{s}.google.com/vt/lyrs=y&x={x}&y={y}&z={z}', {
            maxZoom: 20,
            subdomains: ['mt0', 'mt1', 'mt2', 'mt3'],
            attribution: '&copy; Google Maps'
        }),
        "⛰️ Google Maps Relieve (Terrain)": L.tileLayer('https://{s}.google.com/vt/lyrs=p&x={x}&y={y}&z={z}', {
            maxZoom: 20,
            subdomains: ['mt0', 'mt1', 'mt2', 'mt3'],
            attribution: '&copy; Google Maps'
        })
    };

    // Google Maps Calles como capa inicial por defecto
    baseMaps["🗺️ Google Maps (Calles)"].addTo(map);

    // Selector flotante de capas de Google Maps en la esquina superior derecha
    L.control.layers(baseMaps, null, { position: 'topright', collapsed: true }).addTo(map);

    // Asegurar redimensionamiento correcto inmediato
    setTimeout(() => map.invalidateSize(), 150);
    window.addEventListener('resize', () => map.invalidateSize());

    // Grupo de clusters de marcadores
    const markersCluster = L.markerClusterGroup({
        chunkedLoading: true,
        maxClusterRadius: 40,
        spiderfyOnMaxZoom: true,
        showCoverageOnHover: false
    });
    map.addLayer(markersCluster);

    const markersMap = new Map();

    // Iconos personalizados según categoría y estado en peligro
    function createCustomIcon(category, isDanger) {
        let catClass = 'cultural';
        let iconLetter = 'C';

        if (category === 'Natural') {
            catClass = 'natural';
            iconLetter = 'N';
        } else if (category === 'Mixed') {
            catClass = 'mixed';
            iconLetter = 'M';
        }

        if (isDanger) {
            catClass += ' danger';
            iconLetter = '!';
        }

        return L.divIcon({
            className: `custom-div-pin ${catClass}`,
            html: `<span>${iconLetter}</span>`,
            iconSize: [22, 22],
            iconAnchor: [11, 11],
            popupAnchor: [0, -11]
        });
    }

    // 2. Elementos DOM
    const searchInput = document.getElementById('search-input');
    const clearSearchBtn = document.getElementById('clear-search');
    const categoryPills = document.querySelectorAll('.pill');
    const dangerToggleBtn = document.getElementById('danger-toggle-btn');
    const dangerBadgeCount = document.getElementById('danger-badge-count');
    const countrySelect = document.getElementById('country-select');
    const regionSelect = document.getElementById('region-select');
    
    // Controles de Año (Doble deslizador e inputs por teclado)
    const yearMinInput = document.getElementById('year-min-input');
    const yearMaxInput = document.getElementById('year-max-input');
    const yearMinSlider = document.getElementById('year-min-slider');
    const yearMaxSlider = document.getElementById('year-max-slider');
    const dualSliderTrack = document.getElementById('dual-slider-track');
    const resetYearsBtn = document.getElementById('reset-years-btn');

    // Resumen y ordenación
    const sitesList = document.getElementById('sites-list');
    const resetFiltersBtn = document.getElementById('reset-filters-btn');
    const sortSelect = document.getElementById('sort-select');
    const resultsCountNumber = document.getElementById('results-count-number');
    const chipCulturalCount = document.getElementById('chip-cultural-count');
    const chipNaturalCount = document.getElementById('chip-natural-count');
    const chipMixedCount = document.getElementById('chip-mixed-count');
    const chipDangerCount = document.getElementById('chip-danger-count');

    // Modal de Detalle
    const detailModal = document.getElementById('detail-modal');
    const closeModalBtn = document.getElementById('close-modal-btn');
    const modalTitle = document.getElementById('modal-title');
    const modalLocation = document.getElementById('modal-location');
    const modalCategoryBadge = document.getElementById('modal-category-badge');
    const modalDangerBadge = document.getElementById('modal-danger-badge');
    const modalYear = document.getElementById('modal-year');
    const modalCoords = document.getElementById('modal-coords');
    const modalArea = document.getElementById('modal-area');
    const modalTransboundary = document.getElementById('modal-transboundary');
    const modalDescContent = document.getElementById('modal-desc-content');
    const modalLocateBtn = document.getElementById('modal-locate-btn');

    // Pestañas
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabPanes = document.querySelectorAll('.tab-pane');

    // Itinerarios
    const itineraryForm = document.getElementById('itinerary-form');
    const originSiteSelect = document.getElementById('origin-site-select');
    const destSiteSelect = document.getElementById('dest-site-select');
    const stopsSlider = document.getElementById('stops-slider');
    const stopsVal = document.getElementById('stops-val');
    const calculateRouteBtn = document.getElementById('calculate-route-btn');
    const itinerariesList = document.getElementById('itineraries-list');

    // 3. Gestión de Pestañas
    let statsLoadedOnce = false;
    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-tab');
            tabButtons.forEach(b => b.classList.remove('active'));
            tabPanes.forEach(p => p.classList.remove('active'));

            btn.classList.add('active');
            const targetPane = document.getElementById(targetId);
            if (targetPane) targetPane.classList.add('active');

            if (targetId === 'tab-stats') {
                if (!statsLoadedOnce) {
                    loadStats();
                    statsLoadedOnce = true;
                }
            } else if (targetId === 'tab-itineraries') {
                loadItineraries();
            }
        });
    });

    // 4. Sincronización de Año (Barra única con doble tirador + Inputs por teclado)
    function syncYearControls(source) {
        let min = parseInt(source === 'inputs' || source === 'inputMin' || source === 'inputMax' ? yearMinInput.value : yearMinSlider.value) || 1978;
        let max = parseInt(source === 'inputs' || source === 'inputMin' || source === 'inputMax' ? yearMaxInput.value : yearMaxSlider.value) || 2021;

        min = Math.max(1978, Math.min(2021, min));
        max = Math.max(1978, Math.min(2021, max));

        if (min > max) {
            if (source === 'sliderMin' || source === 'inputMin') {
                max = min;
            } else {
                min = max;
            }
        }

        yearMinInput.value = min;
        yearMaxInput.value = max;
        yearMinSlider.value = min;
        yearMaxSlider.value = max;

        // Gestión dinámica de z-index para evitar que los tiradores se bloqueen al estar juntos
        if (source === 'sliderMin') {
            yearMinSlider.style.zIndex = '5';
            yearMaxSlider.style.zIndex = '3';
        } else if (source === 'sliderMax') {
            yearMaxSlider.style.zIndex = '5';
            yearMinSlider.style.zIndex = '3';
        } else {
            if (min > 2000) {
                yearMinSlider.style.zIndex = '4';
                yearMaxSlider.style.zIndex = '3';
            } else {
                yearMinSlider.style.zIndex = '3';
                yearMaxSlider.style.zIndex = '4';
            }
        }

        // Pintar la barra activa entre los dos puntos
        const pctMin = ((min - 1978) / (2021 - 1978)) * 100;
        const pctMax = ((max - 1978) / (2021 - 1978)) * 100;
        if (dualSliderTrack) {
            dualSliderTrack.style.background = `linear-gradient(to right, #e2e8f0 ${pctMin}%, #0077d4 ${pctMin}%, #0077d4 ${pctMax}%, #e2e8f0 ${pctMax}%)`;
        }

        state.yearMin = min;
        state.yearMax = max;
    }

    if (yearMinSlider && yearMaxSlider) {
        yearMinSlider.addEventListener('mousedown', () => { yearMinSlider.style.zIndex = '5'; yearMaxSlider.style.zIndex = '3'; });
        yearMaxSlider.addEventListener('mousedown', () => { yearMaxSlider.style.zIndex = '5'; yearMinSlider.style.zIndex = '3'; });
        yearMinSlider.addEventListener('touchstart', () => { yearMinSlider.style.zIndex = '5'; yearMaxSlider.style.zIndex = '3'; }, { passive: true });
        yearMaxSlider.addEventListener('touchstart', () => { yearMaxSlider.style.zIndex = '5'; yearMinSlider.style.zIndex = '3'; }, { passive: true });
    }

    // 5. Inicialización de Datos
    async function initApp() {
        syncYearControls('inputs');
        try {
            await Promise.all([
                loadFilterMetadata(),
                fetchSites(),
                loadStats()
            ]);
        } catch (err) {
            console.error('Error al inicializar la aplicación:', err);
        }
    }

    async function loadFilterMetadata() {
        try {
            const [countriesRes, regionsRes] = await Promise.all([
                fetch('/api/countries'),
                fetch('/api/regions')
            ]);
            const countries = await countriesRes.json();
            const regions = await regionsRes.json();

            countries.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c;
                opt.textContent = c;
                countrySelect.appendChild(opt);
            });

            regions.forEach(r => {
                const opt = document.createElement('option');
                opt.value = r;
                opt.textContent = r;
                regionSelect.appendChild(opt);
            });
        } catch (e) {
            console.warn('No se pudieron cargar metadatos de filtros', e);
        }
    }

    function sortSitesList() {
        const criteria = sortSelect ? sortSelect.value : 'year-asc';
        state.filteredSites.sort((a, b) => {
            if (criteria === 'year-asc') return (a.date_inscribed || 0) - (b.date_inscribed || 0);
            if (criteria === 'year-desc') return (b.date_inscribed || 0) - (a.date_inscribed || 0);
            if (criteria === 'name-asc') return (a.name || '').localeCompare(b.name || '');
            if (criteria === 'country-asc') return (a.country || '').localeCompare(b.country || '');
            return 0;
        });
    }

    function updateResultsSummary() {
        if (resultsCountNumber) {
            resultsCountNumber.textContent = state.filteredSites.length.toLocaleString();
        }

        let cult = 0, nat = 0, mix = 0, dang = 0;
        state.filteredSites.forEach(s => {
            if (s.category === 'Cultural') cult++;
            else if (s.category === 'Natural') nat++;
            else if (s.category === 'Mixed') mix++;
            if (s.danger) dang++;
        });

        if (chipCulturalCount) chipCulturalCount.textContent = cult;
        if (chipNaturalCount) chipNaturalCount.textContent = nat;
        if (chipMixedCount) chipMixedCount.textContent = mix;
        if (chipDangerCount) chipDangerCount.textContent = dang;
        if (dangerBadgeCount) dangerBadgeCount.textContent = dang;
    }

    async function fetchSites() {
        const params = new URLSearchParams();

        if (state.searchQuery) params.append('search', state.searchQuery);
        if (state.categories) params.append('category', state.categories);
        if (state.dangerOnly) params.append('danger', 'true');
        if (state.country) params.append('country', state.country);
        if (state.region) params.append('region', state.region);
        if (state.yearMin > 1978) params.append('year_min', state.yearMin);
        if (state.yearMax < 2021) params.append('year_max', state.yearMax);

        try {
            const res = await fetch(`/api/sites?${params.toString()}`);
            const data = await res.json();
            state.filteredSites = data.sites || [];

            if (state.sites.length === 0 && !state.searchQuery && !state.categories) {
                state.sites = [...state.filteredSites];
                populateItinerarySelects(state.sites);
            }

            state.visibleLimit = 200; // Resetear límite visible al filtrar
            sortSitesList();
            updateResultsSummary();
            renderSitesOnMap(state.filteredSites);
            renderSitesList(state.filteredSites);
        } catch (err) {
            console.error('Error al consultar sitios:', err);
        }
    }

    function renderSitesOnMap(sites) {
        markersCluster.clearLayers();
        markersMap.clear();

        sites.forEach(site => {
            if (!site.latitude || !site.longitude) return;

            const icon = createCustomIcon(site.category, site.danger);
            const marker = L.marker([site.latitude, site.longitude], { icon });

            const popupContent = `
                <div style="font-family: Inter, sans-serif; min-width: 210px; max-width: 240px;">
                    <div id="popup-banner-box-${site.id}" style="overflow:hidden; border-radius: 6px 6px 0 0; margin: -13px -13px 8px -13px;">
                        <img class="popup-banner-img hidden" id="popup-img-${site.id}" alt="${site.name}">
                    </div>
                    <div style="font-size: 0.72rem; font-weight: 700; color: ${site.danger ? '#d32f2f' : '#0077d4'}; text-transform: uppercase;">
                        ${site.category} ${site.danger ? '• ⚠️ EN PELIGRO' : ''}
                    </div>
                    <div style="font-weight: 600; font-size: 0.92rem; margin: 4px 0 2px 0; line-height: 1.25;">${site.name}</div>
                    <div style="font-size: 0.78rem; color: #64748b; margin-bottom: 8px;">📍 ${site.country} (${site.date_inscribed})</div>
                    <button class="popup-btn" style="width: 100%; padding: 6px 10px; background: #0077d4; color: white; border: none; border-radius: 4px; font-size: 0.78rem; font-weight: 500; cursor: pointer;" onclick="window.openDetail(${site.id})">
                        Ver Ficha Completa
                    </button>
                </div>
            `;
            marker.bindPopup(popupContent);

            // Cargar foto en el popup del mapa al abrirlo
            marker.on('popupopen', async () => {
                const imgEl = document.getElementById(`popup-img-${site.id}`);
                if (imgEl && !imgEl.src) {
                    const imgs = await fetchSiteImages(site.id);
                    if (imgs && imgs.lead) {
                        imgEl.src = imgs.lead;
                        imgEl.classList.remove('hidden');
                    }
                }
            });

            markersCluster.addLayer(marker);
            markersMap.set(site.id, marker);
        });
    }

    // Renderizar tarjetas en la barra lateral con desplazamiento continuo y miniatura fotográfica
    function renderSitesList(sites) {
        sitesList.innerHTML = '';
        if (sites.length === 0) {
            sitesList.innerHTML = '<p class="empty-state">No se encontraron patrimonios con los filtros seleccionados.</p>';
            return;
        }

        const countToDisplay = Math.min(sites.length, state.visibleLimit);
        for (let i = 0; i < countToDisplay; i++) {
            const s = sites[i];
            const card = document.createElement('div');

            let catType = 'cultural';
            let catEmoji = '🏛️';
            if (s.category === 'Natural') {
                catType = 'natural';
                catEmoji = '🌿';
            } else if (s.category === 'Mixed') {
                catType = 'mixed';
                catEmoji = '🌐';
            }

            card.className = `site-card ${catType}${s.danger ? ' danger' : ''}`;

            card.innerHTML = `
                <div class="site-card-thumb-box" data-site-id="${s.id}">
                    <img class="site-card-thumb-img hidden" alt="${s.name}">
                    <div class="site-card-thumb-fallback">${catEmoji}</div>
                </div>
                <div class="site-card-content">
                    <div class="site-card-header">
                        <span class="site-card-title">${cleanHtml(s.name)}</span>
                        <div style="display:flex; gap:4px; align-items:center; flex-shrink:0;">
                            <span class="badge ${catType}">${s.category}</span>
                            ${s.danger ? '<span class="badge danger">⚠️ Peligro</span>' : ''}
                        </div>
                    </div>
                    <div class="site-card-meta-line">
                        <span class="site-card-country-flag">📍 ${s.country}</span>
                        <span>•</span>
                        <span>${s.region}</span>
                    </div>
                    <div class="site-card-tags">
                        <span class="tag-mini">📅 Año ${s.date_inscribed}</span>
                        <span class="tag-mini">🌐 ${s.latitude.toFixed(2)}°, ${s.longitude.toFixed(2)}°</span>
                        ${s.transboundary ? '<span class="tag-mini" style="background:#e0e7ff; color:#3730a3;">🤝 Transfronterizo</span>' : ''}
                    </div>
                    <div class="site-card-actions">
                        <button class="btn-card-action btn-locate" data-id="${s.id}">📍 Ver en mapa</button>
                        <button class="btn-card-action btn-detail" data-id="${s.id}">📄 Ficha completa</button>
                    </div>
                </div>
            `;

            // Observar miniatura para carga diferida
            const thumbBox = card.querySelector('.site-card-thumb-box');
            if (thumbBox) imageObserver.observe(thumbBox);

            card.querySelector('.btn-locate').addEventListener('click', (e) => {
                e.stopPropagation();
                focusSiteOnMap(s);
            });

            card.querySelector('.btn-detail').addEventListener('click', (e) => {
                e.stopPropagation();
                window.openDetail(s.id);
            });

            card.addEventListener('click', () => {
                focusSiteOnMap(s);
            });

            sitesList.appendChild(card);
        }

        // Si hay más resultados, botón interactivo para desplegar más
        if (sites.length > state.visibleLimit) {
            const loadMoreWrapper = document.createElement('div');
            loadMoreWrapper.style.textAlign = 'center';
            loadMoreWrapper.style.padding = '12px 0 20px 0';

            const loadMoreBtn = document.createElement('button');
            loadMoreBtn.className = 'btn-secondary';
            loadMoreBtn.style.width = '100%';
            loadMoreBtn.style.padding = '10px';
            loadMoreBtn.textContent = `⬇️ Cargar 100 patrimonios más (Mostrando ${state.visibleLimit} de ${sites.length})`;
            loadMoreBtn.addEventListener('click', () => {
                state.visibleLimit += 100;
                renderSitesList(sites);
            });

            loadMoreWrapper.appendChild(loadMoreBtn);
            sitesList.appendChild(loadMoreWrapper);
        }
    }

    function focusSiteOnMap(site) {
        map.flyTo([site.latitude, site.longitude], 8, { duration: 1.2 });
        const marker = markersMap.get(site.id);
        if (marker) {
            markersCluster.zoomToShowLayer(marker, () => {
                marker.openPopup();
            });
        }
    }

    // Modal de Detalle con Galería Fotográfica Múltiple
    let currentGallery = [];
    let currentGalleryIndex = 0;

    const modalMainImg = document.getElementById('modal-main-img');
    const modalPhotoPlaceholder = document.getElementById('modal-photo-placeholder');
    const galleryPrevBtn = document.getElementById('gallery-prev-btn');
    const galleryNextBtn = document.getElementById('gallery-next-btn');
    const galleryCounter = document.getElementById('gallery-counter');
    const galleryThumbnailsStrip = document.getElementById('gallery-thumbnails-strip');

    function setGalleryImage(idx) {
        if (!currentGallery.length) {
            modalPhotoPlaceholder.classList.remove('hidden');
            modalPhotoPlaceholder.innerHTML = '<span>🏛️ Fotografía no disponible en el archivo</span>';
            modalMainImg.classList.add('hidden');
            galleryCounter.textContent = '0 / 0';
            galleryPrevBtn.style.display = 'none';
            galleryNextBtn.style.display = 'none';
            return;
        }

        currentGalleryIndex = (idx + currentGallery.length) % currentGallery.length;
        modalMainImg.style.opacity = '0.3';
        modalMainImg.src = currentGallery[currentGalleryIndex];
        modalMainImg.onload = () => {
            modalMainImg.classList.remove('hidden');
            modalPhotoPlaceholder.classList.add('hidden');
            modalMainImg.style.opacity = '1';
        };

        galleryCounter.textContent = `${currentGalleryIndex + 1} / ${currentGallery.length}`;
        galleryPrevBtn.style.display = currentGallery.length > 1 ? 'flex' : 'none';
        galleryNextBtn.style.display = currentGallery.length > 1 ? 'flex' : 'none';

        // Resaltar miniatura activa
        document.querySelectorAll('.gallery-thumb-item').forEach((item, i) => {
            item.classList.toggle('active', i === currentGalleryIndex);
        });
    }

    galleryPrevBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        setGalleryImage(currentGalleryIndex - 1);
    });

    galleryNextBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        setGalleryImage(currentGalleryIndex + 1);
    });

    window.openDetail = async function(siteId) {
        try {
            const res = await fetch(`/api/sites/${siteId}`);
            if (!res.ok) return;
            const s = await res.json();
            state.selectedSite = s;

            modalTitle.textContent = cleanHtml(s.name);
            modalLocation.textContent = `${s.country} • ${s.region}`;
            modalYear.textContent = s.date_inscribed;
            modalCoords.textContent = `${s.latitude.toFixed(4)}, ${s.longitude.toFixed(4)}`;
            modalArea.textContent = s.area_hectares ? `${s.area_hectares.toLocaleString()} ha` : 'No especificada';
            modalTransboundary.textContent = s.transboundary ? 'Sí (Varios países)' : 'No';
            modalDescContent.innerHTML = s.short_description || '<p>Sin descripción disponible.</p>';

            modalCategoryBadge.className = 'badge';
            if (s.category === 'Cultural') modalCategoryBadge.classList.add('cultural');
            else if (s.category === 'Natural') modalCategoryBadge.classList.add('natural');
            else modalCategoryBadge.classList.add('mixed');
            modalCategoryBadge.textContent = s.category;

            if (s.danger === true || s.danger === 1) {
                modalDangerBadge.classList.remove('hidden');
            } else {
                modalDangerBadge.classList.add('hidden');
            }

            // Preparar estado de la galería
            modalPhotoPlaceholder.classList.remove('hidden');
            modalPhotoPlaceholder.innerHTML = '<span>🏛️ Cargando fotos oficiales...</span>';
            modalMainImg.classList.add('hidden');
            galleryThumbnailsStrip.innerHTML = '';
            galleryCounter.textContent = '...';

            detailModal.classList.remove('hidden');

            // Cargar galería de imágenes oficiales (hasta 6 fotos)
            const imgs = await fetchSiteImages(siteId);
            currentGallery = (imgs && imgs.gallery && imgs.gallery.length) 
                ? imgs.gallery 
                : (imgs && imgs.lead ? [imgs.lead] : []);

            if (currentGallery.length > 0) {
                setGalleryImage(0);

                // Crear tira de miniaturas si hay más de 1 foto
                galleryThumbnailsStrip.innerHTML = '';
                if (currentGallery.length > 1) {
                    currentGallery.forEach((url, i) => {
                        const thumbItem = document.createElement('div');
                        thumbItem.className = `gallery-thumb-item ${i === 0 ? 'active' : ''}`;
                        thumbItem.innerHTML = `<img src="${url}" alt="Foto ${i+1}">`;
                        thumbItem.addEventListener('click', () => setGalleryImage(i));
                        galleryThumbnailsStrip.appendChild(thumbItem);
                    });
                    galleryThumbnailsStrip.style.display = 'flex';
                } else {
                    galleryThumbnailsStrip.style.display = 'none';
                }
            } else {
                setGalleryImage(0);
                galleryThumbnailsStrip.style.display = 'none';
            }
        } catch (e) {
            console.error('Error al abrir detalle:', e);
        }
    };

    closeModalBtn.addEventListener('click', () => {
        detailModal.classList.add('hidden');
    });

    detailModal.addEventListener('click', (e) => {
        if (e.target === detailModal) detailModal.classList.add('hidden');
    });

    modalLocateBtn.addEventListener('click', () => {
        if (state.selectedSite) {
            detailModal.classList.add('hidden');
            focusSiteOnMap(state.selectedSite);
        }
    });

    // 6. Listeners de Filtros
    let debounceTimer;

    // Buscador
    searchInput.addEventListener('input', (e) => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            state.searchQuery = e.target.value.trim();
            fetchSites();
        }, 300);
    });

    clearSearchBtn.addEventListener('click', () => {
        searchInput.value = '';
        state.searchQuery = '';
        fetchSites();
    });

    // Categorías
    categoryPills.forEach(pill => {
        pill.addEventListener('click', () => {
            categoryPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            state.categories = pill.getAttribute('data-category');
            fetchSites();
        });
    });

    // Botón Elegante de Sitios en Peligro
    if (dangerToggleBtn) {
        dangerToggleBtn.addEventListener('click', () => {
            state.dangerOnly = !state.dangerOnly;
            dangerToggleBtn.classList.toggle('active', state.dangerOnly);
            fetchSites();
        });
    }

    // Desplegables País y Región
    countrySelect.addEventListener('change', (e) => {
        state.country = e.target.value;
        fetchSites();
    });

    regionSelect.addEventListener('change', (e) => {
        state.region = e.target.value;
        fetchSites();
    });

    // Doble Deslizador de Años
    if (yearMinSlider && yearMaxSlider) {
        yearMinSlider.addEventListener('input', () => {
            syncYearControls('sliderMin');
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(fetchSites, 350);
        });

        yearMaxSlider.addEventListener('input', () => {
            syncYearControls('sliderMax');
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(fetchSites, 350);
        });
    }

    // Inputs numéricos de Años por teclado
    if (yearMinInput && yearMaxInput) {
        yearMinInput.addEventListener('change', () => {
            syncYearControls('inputMin');
            fetchSites();
        });

        yearMaxInput.addEventListener('change', () => {
            syncYearControls('inputMax');
            fetchSites();
        });

        yearMinInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                syncYearControls('inputMin');
                fetchSites();
            }
        });

        yearMaxInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                syncYearControls('inputMax');
                fetchSites();
            }
        });
    }

    if (resetYearsBtn) {
        resetYearsBtn.addEventListener('click', () => {
            yearMinInput.value = 1978;
            yearMaxInput.value = 2021;
            syncYearControls('inputs');
            fetchSites();
        });
    }

    // Selector de Ordenación
    if (sortSelect) {
        sortSelect.addEventListener('change', () => {
            state.sortCriteria = sortSelect.value;
            sortSitesList();
            renderSitesList(state.filteredSites);
        });
    }

    // Botón Global de Reiniciar Filtros
    resetFiltersBtn.addEventListener('click', () => {
        searchInput.value = '';
        state.searchQuery = '';
        categoryPills.forEach(p => p.classList.remove('active'));
        document.querySelector('.pill[data-category=""]').classList.add('active');
        state.categories = '';
        state.dangerOnly = false;
        if (dangerToggleBtn) dangerToggleBtn.classList.remove('active');
        countrySelect.value = '';
        state.country = '';
        regionSelect.value = '';
        state.region = '';
        yearMinInput.value = 1978;
        yearMaxInput.value = 2021;
        syncYearControls('inputs');
        if (sortSelect) sortSelect.value = 'year-asc';
        fetchSites();
    });

    // 7. Pestaña de Estadísticas
    async function loadStats() {
        try {
            const res = await fetch('/api/stats');
            const data = await res.json();

            document.getElementById('stat-total-sites').textContent = data.summary.total_sites;
            document.getElementById('stat-danger-sites').textContent = data.summary.sites_in_danger;
            document.getElementById('stat-total-countries').textContent = data.summary.total_countries;

            const catContainer = document.getElementById('stats-category-bars');
            catContainer.innerHTML = '';
            const total = data.summary.total_sites || 1;
            data.categories.forEach(c => {
                const pct = ((c.count / total) * 100).toFixed(1);
                catContainer.appendChild(createBarRow(c.category, c.count, `${pct}%`, pct));
            });

            const regContainer = document.getElementById('stats-region-bars');
            regContainer.innerHTML = '';
            data.regions.forEach(r => {
                const pct = ((r.count / total) * 100).toFixed(1);
                regContainer.appendChild(createBarRow(r.region, r.count, `${pct}%`, pct));
            });

            const countryContainer = document.getElementById('stats-country-bars');
            countryContainer.innerHTML = '';
            const maxCountryCount = data.top_countries[0]?.count || 1;
            data.top_countries.forEach(cp => {
                const pct = ((cp.count / maxCountryCount) * 100).toFixed(1);
                countryContainer.appendChild(createBarRow(cp.country, cp.count, `${cp.count} sitios`, pct));
            });
        } catch (e) {
            console.error('Error al cargar estadísticas:', e);
        }
    }

    function createBarRow(label, count, valueText, pct) {
        const row = document.createElement('div');
        row.className = 'stat-bar-row';
        row.innerHTML = `
            <div class="stat-bar-labels">
                <span>${label}</span>
                <strong>${valueText}</strong>
            </div>
            <div class="stat-bar-bg">
                <div class="stat-bar-fill" style="width: ${pct}%"></div>
            </div>
        `;
        return row;
    }

    // 8. Pestaña de Itinerarios (3er Servicio)
    function populateItinerarySelects(sites) {
        const sorted = [...sites].sort((a,b) => a.name.localeCompare(b.name));
        originSiteSelect.innerHTML = '<option value="">Selecciona origen...</option>';
        destSiteSelect.innerHTML = '<option value="">Selecciona destino...</option>';

        sorted.forEach(s => {
            const cleanTitle = cleanHtml(s.name);
            const opt1 = document.createElement('option');
            opt1.value = s.id;
            opt1.textContent = `${cleanTitle} (${s.country})`;
            originSiteSelect.appendChild(opt1);

            const opt2 = document.createElement('option');
            opt2.value = s.id;
            opt2.textContent = `${cleanTitle} (${s.country})`;
            destSiteSelect.appendChild(opt2);
        });
    }

    stopsSlider.addEventListener('input', (e) => {
        stopsVal.textContent = e.target.value;
    });

    itineraryForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const title = document.getElementById('itinerary-title').value;
        const originId = parseInt(originSiteSelect.value);
        const destId = parseInt(destSiteSelect.value);
        const maxStops = parseInt(stopsSlider.value);

        if (originId === destId) {
            alert('El sitio de origen y destino deben ser diferentes.');
            return;
        }

        calculateRouteBtn.disabled = true;
        calculateRouteBtn.textContent = '⏳ Enviando al 3er Servicio...';

        try {
            const res = await fetch('/api/itineraries', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    title,
                    origin_site_id: originId,
                    destination_site_id: destId,
                    max_stops: maxStops
                })
            });

            if (res.ok) {
                document.getElementById('itinerary-title').value = '';
                await loadItineraries();
                alert('¡Solicitud enviada con éxito! El Worker procesará el itinerario óptimo.');
            } else {
                alert('Error al crear la solicitud de ruta.');
            }
        } catch (err) {
            console.error('Error:', err);
            alert('Error de conexión.');
        } finally {
            calculateRouteBtn.disabled = false;
            calculateRouteBtn.textContent = '🚀 Calcular Itinerario Óptimo';
        }
    });

    async function loadItineraries() {
        try {
            const res = await fetch('/api/itineraries');
            const data = await res.json();
            itinerariesList.innerHTML = '';

            if (data.length === 0) {
                itinerariesList.innerHTML = '<p class="empty-state">No hay rutas calculadas aún.</p>';
                return;
            }

            data.forEach(item => {
                const card = document.createElement('div');
                card.className = 'itinerary-card';
                
                const statusBadge = item.status === 'COMPLETED' 
                    ? '<span class="badge natural">Completado</span>'
                    : (item.status === 'PROCESSING' 
                        ? '<span class="badge cultural">En proceso</span>' 
                        : '<span class="badge danger">Pendiente</span>');

                card.innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span class="itinerary-card-title">${item.title}</span>
                        ${statusBadge}
                    </div>
                    <div class="itinerary-card-meta">
                        ${item.origin_name} ➔ ${item.destination_name}
                    </div>
                    <div style="font-size:0.76rem; color:#64748b; display:flex; justify-content:space-between; align-items:center;">
                        <span>${item.total_distance_km ? `${Math.round(item.total_distance_km).toLocaleString()} km` : 'Calculando distancia...'}</span>
                        ${item.status === 'COMPLETED' ? `<button class="btn-text" onclick="window.viewRoute(${item.id})">🗺️ Ver en mapa</button>` : ''}
                    </div>
                `;
                itinerariesList.appendChild(card);
            });
        } catch (e) {
            console.error('Error al listar itinerarios:', e);
        }
    }

    window.viewRoute = async function(itineraryId) {
        try {
            const res = await fetch(`/api/itineraries/${itineraryId}`);
            const data = await res.json();
            if (!data || !data.route_data || !data.route_data.stops) {
                alert('La ruta aún no tiene coordenadas generadas.');
                return;
            }

            if (state.itineraryRouteLayer) {
                map.removeLayer(state.itineraryRouteLayer);
            }

            const latlngs = data.route_data.stops.map(s => [s.latitude, s.longitude]);
            const polyline = L.polyline(latlngs, {
                color: '#c69214',
                weight: 4,
                opacity: 0.85,
                dashArray: '6, 8'
            });

            state.itineraryRouteLayer = L.featureGroup([polyline]);
            
            data.route_data.stops.forEach((s, idx) => {
                const stopMarker = L.circleMarker([s.latitude, s.longitude], {
                    radius: 7,
                    fillColor: idx === 0 ? '#0077d4' : (idx === data.route_data.stops.length - 1 ? '#2e7d32' : '#c69214'),
                    color: '#fff',
                    weight: 2,
                    fillOpacity: 1
                }).bindPopup(`<b>Parada ${idx + 1}:</b> ${s.name} (${s.country})`);
                state.itineraryRouteLayer.addLayer(stopMarker);
            });

            state.itineraryRouteLayer.addTo(map);
            map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
        } catch (e) {
            console.error('Error al pintar ruta:', e);
        }
    };

    // Iniciar
    initApp();
});
