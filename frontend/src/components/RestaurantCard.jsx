import React from "react";
import { ArrowUpRight, Clock, MapPin, Star, Utensils } from "lucide-react";

const CUISINE_ACCENTS = {
  "South Indian": { tint: "#F7EDE0", accent: "#B45309", label: "Filter coffee & crisp dosas" },
  "North Indian": { tint: "#F9E7E2", accent: "#C2410C", label: "Slow-simmered gravies & naan" },
  Chinese: { tint: "#F4ECE8", accent: "#991B1B", label: "Wok-tossed noodles & bowls" },
  Biryani: { tint: "#FAF0DC", accent: "#A16207", label: "Fragrant saffron rice pots" },
  "Street Food": { tint: "#F6E8EE", accent: "#9D174D", label: "Crisp chaats & evening bites" },
  Desserts: { tint: "#F9EBF0", accent: "#BE185D", label: "Handcrafted sweet plates" },
  Continental: { tint: "#E8F1EC", accent: "#166534", label: "Fresh plates & warm bakes" },
};

function getAccent(cuisine) {
  const key = Object.keys(CUISINE_ACCENTS).find((k) =>
    String(cuisine || "").toLowerCase().includes(k.toLowerCase())
  );
  return key
    ? CUISINE_ACCENTS[key]
    : { tint: "#F2ECE4", accent: "#4A4038", label: "Freshly prepared daily" };
}

export function RestaurantCard({ restaurant, onOpenMenu }) {
  const theme = getAccent(restaurant.cuisine);

  return (
    <article
      className="group flex flex-col justify-between overflow-hidden rounded-2xl border border-[#E8DFD2] bg-white/90 backdrop-blur-sm transition duration-200 hover:-translate-y-0.5 hover:border-[#D94826]/40 hover:bg-white hover:shadow-[0_14px_32px_-16px_rgba(31,27,24,0.22)]"
    >
      {/* Editorial warm top band — tactile & understated */}
      <div
        className="flex items-center justify-between px-4 py-3 border-b border-[#EFE8DC]"
        style={{ backgroundColor: theme.tint }}
      >
        <div>
          <span
            className="text-[10px] font-bold uppercase tracking-[0.14em]"
            style={{ color: theme.accent }}
          >
            {restaurant.cuisine}
          </span>
          <p className="text-[11px] text-[#6F655C]">{theme.label}</p>
        </div>

        <div className="flex flex-col items-end gap-1">
          <span className="inline-flex items-center gap-0.5 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-[#1F1B18] shadow-sm">
            {restaurant.rating ?? "—"} <Star className="h-3 w-3 fill-amber-500 text-amber-500" />
          </span>
          <span
            className={`inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wide ${
              restaurant.is_open ? "text-emerald-700" : "text-[#8C7F74]"
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                restaurant.is_open ? "bg-emerald-600" : "bg-[#B5A99D]"
              }`}
            />
            {restaurant.is_open ? "Open now" : "Closed now"}
          </span>
        </div>
      </div>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <h3 className="font-display text-xl font-bold leading-snug tracking-tight text-[#1F1B18] transition group-hover:text-[#D94826]">
            {restaurant.name}
          </h3>

          {restaurant.description && (
            <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-[#6F655C]">
              {restaurant.description}
            </p>
          )}

          <div className="mt-3.5 flex flex-wrap items-center gap-2 text-[11px] font-medium text-[#574E46]">
            <span className="inline-flex items-center gap-1 rounded-full bg-[#FAF7F2] px-2.5 py-1 border border-[#EFE8DC]">
              <MapPin className="h-3 w-3 text-[#D94826]" /> {restaurant.city}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-[#FAF7F2] px-2.5 py-1 border border-[#EFE8DC]">
              <Utensils className="h-3 w-3 text-[#8C7F74]" /> {restaurant.dish_count ?? 0} dishes
            </span>
            {restaurant.opening_hours && (
              <span className="inline-flex items-center gap-1 rounded-full bg-[#FAF7F2] px-2.5 py-1 border border-[#EFE8DC]">
                <Clock className="h-3 w-3 text-[#8C7F74]" /> {restaurant.opening_hours}
              </span>
            )}
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-[#F0EAE0] pt-3">
          <span className="text-[11px] font-medium text-[#8C7F74]">
            {restaurant.avg_price ? `Avg ₹${restaurant.avg_price}` : "Safety-checked menu"}
          </span>
          <button
            onClick={() => onOpenMenu(restaurant)}
            className="inline-flex items-center gap-1 rounded-full bg-[#1F1B18] px-3.5 py-1.5 text-xs font-semibold text-[#FAF7F2] transition hover:bg-[#D94826]"
          >
            View Menu
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </article>
  );
}
