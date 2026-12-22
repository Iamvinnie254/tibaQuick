import { create } from "zustand";
import { createJSONStorage, persist, type StateStorage } from "zustand/middleware";
import { Platform } from "react-native";
import * as SecureStore from "expo-secure-store";

import type { FacilityMedicine } from "@/services/healthcare";

export interface CartItem {
  listing: FacilityMedicine;
  quantity: number;
}

interface CartState {
  facilityId: number | null;
  facilityName: string;
  items: CartItem[];

  addItem: (listing: FacilityMedicine, replaceFacilityCart?: boolean) => "added" | "needs-confirmation";
  removeItem: (listingId: number) => void;
  changeQuantity: (listingId: number, quantity: number) => void;
  clearCart: () => void;

  itemCount: () => number;
  subtotal: () => number;
}

const cartStorage: StateStorage = {
  getItem: (key) =>
    Platform.OS === "web"
      ? globalThis.localStorage.getItem(key)
      : SecureStore.getItemAsync(key),
  setItem: (key, value) =>
    Platform.OS === "web"
      ? globalThis.localStorage.setItem(key, value)
      : SecureStore.setItemAsync(key, value),
  removeItem: (key) =>
    Platform.OS === "web"
      ? globalThis.localStorage.removeItem(key)
      : SecureStore.deleteItemAsync(key),
};

export const useCart = create<CartState>()(persist((set, get) => ({
  facilityId: null,
  facilityName: "",
  items: [],

  addItem: (listing, replaceFacilityCart = false) => {
    if (
      get().facilityId !== null &&
      get().facilityId !== listing.facility &&
      !replaceFacilityCart
    ) {
      return "needs-confirmation";
    }

    set((state) => {
      // One order is fulfilled by one pharmacy.
      const currentItems =
        replaceFacilityCart && state.facilityId !== null && state.facilityId !== listing.facility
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
    return "added";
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
}), {
  name: "tibaquick-cart-v1",
  storage: createJSONStorage(() => cartStorage),
  partialize: (state) => ({
    facilityId: state.facilityId,
    facilityName: state.facilityName,
    items: state.items,
  }),
}));
