import { create } from "zustand";

type PharmacyState = {
  selectedFacilityId: number | null;
  setSelectedFacilityId: (facilityId: number) => void;
};

export const usePharmacyStore = create<PharmacyState>((set) => ({
  selectedFacilityId: null,
  setSelectedFacilityId: (selectedFacilityId) => set({ selectedFacilityId }),
}));
