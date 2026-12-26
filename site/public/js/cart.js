const STORAGE_KEY = "studio_bag_v1";
const listeners = new Set();

function readBag() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeBag(items) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Ignore storage quota errors in restricted browsing modes
  }
  notify();
}

function notify() {
  const snapshot = readBag();
  for (const fn of listeners) {
    try {
      fn(snapshot);
    } catch {
      // keep other subscribers alive
    }
  }
}

export function getBag() {
  return readBag();
}

export function getBagCount() {
  return readBag().reduce((sum, item) => sum + (Number(item.quantity) || 0), 0);
}

export function subscribeBag(fn) {
  listeners.add(fn);
  fn(readBag());
  return () => listeners.delete(fn);
}

export function addToBag({ slug, swatch = "", personalization = "", quantity = 1 }) {
  const bag = readBag();
  const normSlug = String(slug || "").toLowerCase();
  const normSwatch = String(swatch || "").trim();
  const normPers = String(personalization || "").trim();
  const addQty = Math.max(1, Math.min(20, Number(quantity) || 1));

  const idx = bag.findIndex(
    (entry) =>
      entry.slug === normSlug &&
      (entry.swatch || "") === normSwatch &&
      (entry.personalization || "") === normPers
  );

  if (idx >= 0) {
    bag[idx].quantity = Math.min(20, (Number(bag[idx].quantity) || 0) + addQty);
  } else {
    bag.push({
      slug: normSlug,
      swatch: normSwatch,
      personalization: normPers,
      quantity: addQty
    });
  }

  writeBag(bag);
}

export function updateBagQty(index, delta) {
  const bag = readBag();
  if (index < 0 || index >= bag.length) return;
  const nextQty = (Number(bag[index].quantity) || 1) + delta;
  if (nextQty <= 0) {
    bag.splice(index, 1);
  } else {
    bag[index].quantity = Math.min(20, nextQty);
  }
  writeBag(bag);
}

export function removeFromBag(index) {
  const bag = readBag();
  if (index < 0 || index >= bag.length) return;
  bag.splice(index, 1);
  writeBag(bag);
}

export function clearBag() {
  writeBag([]);
}
