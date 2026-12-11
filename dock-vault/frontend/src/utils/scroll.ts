// Lógica pura del carrusel de chips (ChipScroller): qué flechas mostrar y cuánto desplazar.

const EDGE_TOLERANCE = 4; // píxeles de margen para no parpadear por redondeos del navegador

export function scrollEdges(scrollLeft: number, clientWidth: number, scrollWidth: number) {
  return {
    left: scrollLeft > EDGE_TOLERANCE,
    right: scrollLeft + clientWidth < scrollWidth - EDGE_TOLERANCE,
  };
}

// Cada pulsación avanza ~70 % del ancho visible (se siguen viendo un par de chips del tramo anterior)
export function scrollStep(clientWidth: number): number {
  return Math.max(120, Math.round(clientWidth * 0.7));
}

// Posición para centrar un elemento dentro del carrusel, sin salirse de los límites
export function centeredScroll(itemLeft: number, itemWidth: number, clientWidth: number, scrollWidth: number): number {
  const target = itemLeft - (clientWidth - itemWidth) / 2;
  return Math.min(Math.max(0, target), Math.max(0, scrollWidth - clientWidth));
}
