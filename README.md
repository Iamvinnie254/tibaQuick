# tibaQuick
A mobile app built on react native and expo to facilitate online medicine ordering and delivery alongside listing available and open health centres near the user for quick health services facilitation. 

## Local development

From the repository root, start PostgreSQL and prepare the backend:

```bash
docker compose up -d
cd backend
python3 manage.py migrate
python3 manage.py seed_demo_data
python3 manage.py runserver 0.0.0.0:8000
```

The seed command can be rerun safely. It creates a demo customer (`demo.customer` / `TibaQuickDemo123!`), a pharmacy, a hospital, a clinic, and three pharmacy medicine listings. These are development-only credentials and records.

Set `EXPO_PUBLIC_API_URL` in `mobile/.env` to `http://<computer-lan-ip>:8000/api/v1` for a physical device. Android emulators can use `http://10.0.2.2:8000/api/v1`; local web and iOS simulators can use `http://127.0.0.1:8000/api/v1`. Start Expo from `mobile` with `npx expo start`.

## milestones
1. Milestone 1: Development environment
   Our current milestone
   - Ubuntu development tools.
   - Node.js and Expo.
   - GitHub repository.
   - React Native application running.
   - Django backend environment.
2. Milestone 2: UI/UX and application foundation
   - Branding and design system.
   - Application navigation.
   - Welcome and onboarding screens.
   - Authentication interfaces.
   - Home screen and navigation tabs.
3. Milestone 3: Backend and authentication
   - Django REST API.
   - PostgreSQL database.
   - User registration and login.
   - User roles and permissions.
   - API integration.
4. Milestone 4: Pharmacy marketplace
   - Pharmacy listings.
   - Medicine categories.
   - Product search and filtering.
   - Product details.
   - Shopping cart.
5. Milestone 5: Prescriptions and checkout
   - Prescription upload simulation.
   - Pharmacist review workflow.
   - Prescription status.
   - Checkout.
   - Simulated M-Pesa payments.
6. Milestone 6: Healthcare discovery
   - Location permissions.
   - Nearby hospitals and clinics.
   - Maps and directions.
   - Operating hours.
   - Verified opening-status information.
7. Milestone 7: Orders and delivery
   - Order management.
   - Delivery assignment.
   - Delivery status.
   - Live location simulation.
   - Push notifications.
8. Milestone 8: Quality assurance and deployment
   - Functional testing.
   - API testing.
   - Security testing.
   - Performance optimization.
   - Android release build.
   - Portfolio documentation and screenshots.



   ## Backend

1. Phase 1 – Users and authentication
   - Custom user model.
   - Registration and login.
   - User roles and permissions.
   - Profile management.
   - Token-based authentication for the mobile application.
2. Phase 2 – Pharmacy management
   - Pharmacy registration.
   - Pharmacy profiles.
   - Verification workflow.
   - Pharmacy operating hours and locations.
3. Phase 3 – Medicine catalogue
   - Medicine categories.
   - Medicine information.
   - Pharmacy-specific pricing and inventory.
   - Search and filtering.
4. Phase 4 – Prescription management
   - Prescription submission.
   - Prescription document handling.
   - Pharmacist review.
   - Approval and rejection workflows.
5. Phase 5 – Orders and payments
   - Shopping cart.
   - Checkout.
   - Order processing.
   - M-Pesa integration.
6. Phase 6 – Deliveries and healthcare facilities
   - Delivery assignments and tracking.
   - Nearby hospitals, clinics and pharmacies.
   - Location-based searches.
   - Operating hours and availability.
