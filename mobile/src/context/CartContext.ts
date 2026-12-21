import { create } from "zustand";

import type { FacilityMedicine } from "@/services/healthcare";

export interface CartItem {
  listing: FacilityMedicine;
  quantity: number;
}

interface CartState {
  facilityId: number | null;
  facilityName: string;
  items: CartItem[];

  addItem: (listing: FacilityMedicine) => void;
  removeItem: (listingId: number) => void;
  changeQuantity: (listingId: number, quantity: number) => void;
  clearCart: () => void;

  itemCount: () => number;
  subtotal: () => number;
}

export const useCart = create<CartState>((set, get) => ({
  facilityId: null,
  facilityName: "",
  items: [],

  addItem: (listing) => {
    set((state) => {
      // One order is fulfilled by one pharmacy.
      const currentItems =
        state.facilityId !== null && state.facilityId !== listing.facility
          ? []
          : state.items;

      const existing = currentItems.find(
        (item) => item.listing.id === listing.id,
      );

      if (existing) {
        return {
          facilityId: listing.facility,
          facilityName: listing.facility_name,
          items: currentItems.map((item) =>
            item.listing.id === listing.id
              ? {
                  ...item,
                  quantity: Math.min(item.quantity + 1, listing.stock_quantity),
                }
              : item,
          ),
        };
      }

      return {
        facilityId: listing.facility,
        facilityName: listing.facility_name,
        items: [
          ...currentItems,
          {
            listing,
            quantity: 1,
          },
        ],
      };
    });
  },

  removeItem: (listingId) => {
    set((state) => {
      const items = state.items.filter((item) => item.listing.id !== listingId);

      return {
        items,
        facilityId: items.length ? state.facilityId : null,
        facilityName: items.length ? state.facilityName : "",
      };
    });
  },

  changeQuantity: (listingId, quantity) => {
    set((state) => ({
      items: state.items.map((item) =>
        item.listing.id === listingId
          ? {
              ...item,
              quantity: Math.max(
                1,
                Math.min(quantity, item.listing.stock_quantity),
              ),
            }
          : item,
      ),
    }));
  },

  clearCart: () => {
    set({
      facilityId: null,
      facilityName: "",
      items: [],
    });
  },

  itemCount: () =>
    get().items.reduce((total, item) => total + item.quantity, 0),

  subtotal: () =>
    get().items.reduce(
      (total, item) => total + Number(item.listing.price) * item.quantity,
      0,
    ),
}));
