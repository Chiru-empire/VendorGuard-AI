# VendorGuard independent test documents
**Important: demo_data.py was not available when these were built, so TC01-TC05 use new fictional values. They do NOT match the app's prefilled demo data.** Either enter the fields below under Manual onboarding, or regenerate with `--app-dir` (see the script header) and then use Load Demo for TC01-TC05.

## How to run a case
1. Choose Manual onboarding and enter the fields listed for the case (or Load Demo for TC01-TC05 after regenerating).
2. Under Banking & Documents, upload or Replace each card with the files in `documents/TCxx/`.
3. Click Run verification.

## Cases that need an order or an extra step
- **TC02**: first run TC01 and confirm it is APPROVED, so its account is on record. (With regenerated demo data the record should already exist.)
- **TC05, manual route**: enter the TC05 fields but use the previous bank values below, upload GST and previous bank letter, omit PAN so the case is PENDING. Then in Review Queue choose Resubmit with corrections, change to the new bank values, and upload GST, PAN and the updated bank letter. Loaded demo data already links the previous application.
- **TC07**: upload nothing in the PAN card. **TC06**: upload the delivery note in the PAN card.
- Re-running a case against a database that already holds it can change historical-risk results.

Previous bank values (TC05):
- `account_holder` = `Saffron Grid Office Supplies LLP`
- `account_number` = `000781100245`
- `ifsc` = `VGSB0000456`

## Document design
- Fictional issuers only: **CHIRU BANK** and **CHIRU GOVT**, with original cartoon artwork. No official emblems, seals, signatures, QR codes or card designs.
- Field labels, placement and layouts vary, with unrelated fields added as noise. Tax certificates (except TC10) have a second page of schedules.
- Scanned-style, no text layer: TC03 GST, TC05 previous bank letter, TC07 bank letter, TC08 PAN. TC09 bank letter is deliberately unreadable.
- `bank_name` is `CHIRU BANK` in every case. IFSC values keep their original synthetic `VGSB` prefix so scenario data is unchanged.
- With Load Demo, check that the prefilled bank name is `CHIRU BANK`; edit it if your demo data uses another name.

## Caveats
Expected decisions are inferred from validator.py (critical failure rejects, other failures hold as pending). The decision engine and parser (vendor_backend.py, extractor.py) were not available, and no case has been run through the app or Gemini.
Process real documents only with your consent controls; these files are synthetic.

## Fields per case
### TC01
Expected **APPROVED**. Form and all three documents agree.

- `legal_name` = `Deccan Fernleaf Packaging Private Limited`
- `trade_name` = `Fernleaf Packaging`
- `business_type` = `Private Limited`
- `country` = `India`
- `state` = `Telangana`
- `address` = `Unit 14, Sample Industrial Park, Telangana 500099`
- `contact_name` = `Anika Sen`
- `email` = `accounts@fernleaf.example`
- `pan` = `AAKCD4821M`
- `gstin` = `36AAKCD4821M1ZC`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Deccan Fernleaf Packaging Private Limited`
- `account_number` = `004512009871`
- `ifsc` = `VGSB0001234`

### TC02
Expected **PENDING**. Account and IFSC already belong to an approved vendor with a different PAN.

- `legal_name` = `Kaveri Bluepeak Logistics Private Limited`
- `trade_name` = `Bluepeak Logistics`
- `business_type` = `Private Limited`
- `country` = `India`
- `state` = `Karnataka`
- `address` = `22 Specimen Road, Karnataka`
- `contact_name` = `Rohan Iyer`
- `email` = `accounts@bluepeak.example`
- `pan` = `AAFCK7310Q`
- `gstin` = `29AAFCK7310Q1ZZ`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Kaveri Bluepeak Logistics Private Limited`
- `account_number` = `004512009871`
- `ifsc` = `VGSB0001234`

### TC03
Expected **APPROVED**. Proprietor's legal name differs from trade name, which is legitimate.

- `legal_name` = `Meera Raghavan`
- `trade_name` = `Lotus Loom Crafts`
- `business_type` = `Sole Proprietorship`
- `country` = `India`
- `state` = `Tamil Nadu`
- `address` = `22 Specimen Road, Tamil Nadu`
- `contact_name` = `Meera Raghavan`
- `email` = `accounts@lotusloom.example`
- `pan` = `BQXPR5502K`
- `gstin` = `33BQXPR5502K1ZA`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Meera Raghavan`
- `account_number` = `000230045678`
- `ifsc` = `VGSB0001234`

### TC04
Expected **REJECTED**. PAN inside the GSTIN differs from the submitted PAN.

- `legal_name` = `Orbit Quill Components Private Limited`
- `trade_name` = `Orbit Quill`
- `business_type` = `Private Limited`
- `country` = `India`
- `state` = `Maharashtra`
- `address` = `22 Specimen Road, Maharashtra`
- `contact_name` = `Dev Kulkarni`
- `email` = `accounts@orbitquill.example`
- `pan` = `AAGCO1188H`
- `gstin` = `27AAGCO2299J1ZY`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Orbit Quill Components Private Limited`
- `account_number` = `001188220033`
- `ifsc` = `VGSB0001234`

### TC05
Expected **PENDING**. Bank details differ from the previous submission with the same PAN.

- `legal_name` = `Saffron Grid Office Supplies LLP`
- `trade_name` = `Saffron Grid`
- `business_type` = `LLP`
- `country` = `India`
- `state` = `Telangana`
- `address` = `Unit 14, Sample Industrial Park, Telangana 500099`
- `contact_name` = `Farah Ali`
- `email` = `accounts@saffrongrid.example`
- `pan` = `AAMFS6624D`
- `gstin` = `36AAMFS6624D1Z3`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Saffron Grid Office Supplies LLP`
- `account_number` = `009934550012`
- `ifsc` = `VGSB0001234`

### TC06
Expected **PENDING**. A delivery note sits in the PAN slot.

- `legal_name` = `Marigold Tern Services Private Limited`
- `trade_name` = `Marigold Tern`
- `business_type` = `Private Limited`
- `country` = `India`
- `state` = `Telangana`
- `address` = `Unit 14, Sample Industrial Park, Telangana 500099`
- `contact_name` = `Kiran Bose`
- `email` = `accounts@marigoldtern.example`
- `pan` = `AAHCM3047L`
- `gstin` = `36AAHCM3047L1Z8`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Marigold Tern Services Private Limited`
- `account_number` = `000612340987`
- `ifsc` = `VGSB0001234`

### TC07
Expected **PENDING**. No PAN document is supplied.

- `legal_name` = `Cobalt Banyan Interiors LLP`
- `trade_name` = `Cobalt Banyan`
- `business_type` = `LLP`
- `country` = `India`
- `state` = `Karnataka`
- `address` = `22 Specimen Road, Karnataka`
- `contact_name` = `Nisha Menon`
- `email` = `accounts@cobaltbanyan.example`
- `pan` = `AAPFC9052R`
- `gstin` = `29AAPFC9052R1ZE`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Cobalt Banyan Interiors LLP`
- `account_number` = `007700120045`
- `ifsc` = `VGSB0001234`

### TC08
Expected **PENDING**. Bank beneficiary is not the legal entity.

- `legal_name` = `Nilgiri Harbour Foods Private Limited`
- `trade_name` = `Harbour Foods`
- `business_type` = `Private Limited`
- `country` = `India`
- `state` = `Tamil Nadu`
- `address` = `22 Specimen Road, Tamil Nadu`
- `contact_name` = `Vikram Das`
- `email` = `accounts@harbourfoods.example`
- `pan` = `AADCN5519E`
- `gstin` = `33AADCN5519E1ZR`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Nimbus Trade Agencies`
- `account_number` = `000045671230`
- `ifsc` = `VGSB0001234`

### TC09
Expected **PENDING**. Bank letter is a badly degraded scan.

- `legal_name` = `Amber Kite Electricals Private Limited`
- `trade_name` = `Amber Kite`
- `business_type` = `Private Limited`
- `country` = `India`
- `state` = `Maharashtra`
- `address` = `22 Specimen Road, Maharashtra`
- `contact_name` = `Sana Shaikh`
- `email` = `accounts@amberkite.example`
- `pan` = `AACCA8163T`
- `gstin` = `27AACCA8163T1ZX`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Amber Kite Electricals Private Limited`
- `account_number` = `002003004005`
- `ifsc` = `VGSB0001234`

### TC10
Expected **APPROVED**. Unfamiliar layouts carry consistent information.

- `legal_name` = `Juniper Vale Analytics LLP`
- `trade_name` = `Juniper Vale`
- `business_type` = `LLP`
- `country` = `India`
- `state` = `Telangana`
- `address` = `Unit 14, Sample Industrial Park, Telangana 500099`
- `contact_name` = `Arjun Nair`
- `email` = `accounts@junipervale.example`
- `pan` = `AAQFJ2786B`
- `gstin` = `36AAQFJ2786B1Z5`
- `bank_name` = `CHIRU BANK`
- `account_holder` = `Juniper Vale Analytics LLP`
- `account_number` = `000999111222`
- `ifsc` = `VGSB0001234`
