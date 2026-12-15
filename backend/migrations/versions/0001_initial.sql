create table employees (
    id uuid primary key,
    first_name text not null check (first_name=btrim(first_name) and first_name<>''),
    last_name text not null check (last_name=btrim(last_name) and last_name<>''),
    email text not null unique check (email=btrim(email) and email<>''),
    password_hash text not null check (password_hash=btrim(password_hash) and password_hash<>''),
    role text not null check (role=btrim(role) and role<>''),
    is_active boolean not null,
    created_at timestamptz not null
);

create table patients (
    id uuid primary key,
    first_name text not null check (first_name=btrim(first_name) and first_name<>''),
    last_name text not null check (last_name=btrim(last_name) and last_name<>''),
    date_of_birth date not null,
    phone text check (phone=btrim(phone) and phone<>''),
    address text check (address=btrim(address) and address<>''),
    created_at timestamptz not null
);

create table prescribers (
    id uuid primary key,
    first_name text not null check (first_name=btrim(first_name) and first_name<>''),
    last_name text not null check (last_name=btrim(last_name) and last_name<>''),
    license_number text not null check (license_number=btrim(license_number) and license_number<>''),
    phone text check (phone=btrim(phone) and phone<>''),
    address text check (address=btrim(address) and address<>'')
);

create table medications (
    id uuid primary key,
    name text not null check (name=btrim(name) and name<>''),
    generic_name text not null check (generic_name=btrim(generic_name) and generic_name<>''),
    strength text not null check (strength=btrim(strength) and strength<>''),
    dosage_form text not null check (dosage_form=btrim(dosage_form) and dosage_form<>''),
    dispensing_unit text not null check (dispensing_unit=btrim(dispensing_unit) and dispensing_unit<>''),
    demo_unit_price numeric(12,2) not null check (demo_unit_price >= 0 and demo_unit_price <> 'NaN'),
    is_active boolean not null
);

create table medication_products (
    id uuid primary key,
    medication_id uuid not null references medications(id) on update restrict on delete restrict,
    brand_name text check (brand_name=btrim(brand_name) and brand_name<>''),
    manufacturer text not null check (manufacturer=btrim(manufacturer) and manufacturer<>''),
    product_code text not null check (product_code=btrim(product_code) and product_code<>''),
    is_active boolean not null
);

create table medication_packages (
    id uuid primary key,
    product_id uuid not null references medication_products(id) on update restrict on delete restrict,
    ndc text check (ndc=btrim(ndc) and ndc<>''),
    package_description text not null check (package_description=btrim(package_description) and package_description<>''),
    dispensing_units_per_package integer not null,
    is_active boolean not null
);

create table prescriptions (
    id uuid primary key,
    patient_id uuid not null references patients(id) on update restrict on delete restrict,
    prescriber_id uuid not null references prescribers(id) on update restrict on delete restrict,
    medication_id uuid not null references medications(id) on update restrict on delete restrict,
    created_by uuid not null references employees(id) on update restrict on delete restrict,
    prescription_number text not null unique check (prescription_number=btrim(prescription_number) and prescription_number<>''),
    quantity_authorized integer not null,
    refills_authorized integer not null,
    directions text not null check (directions=btrim(directions) and directions<>''),
    written_date date not null,
    expiration_date date not null,
    status text not null check (status=btrim(status) and status<>''),
    created_at timestamptz not null
);

create table fill_cycles (
    id uuid primary key,
    prescription_id uuid not null references prescriptions(id) on update restrict on delete restrict,
    cycle_number integer not null
);

create table dispensings (
    id uuid primary key,
    fill_cycle_id uuid not null references fill_cycles(id) on update restrict on delete restrict,
    prepared_by uuid not null references employees(id) on update restrict on delete restrict,
    verified_role text check (verified_role=btrim(verified_role) and verified_role<>''),
    gross_amount numeric(12,2) not null check (gross_amount >= 0 and gross_amount <> 'NaN'),
    verified_by uuid references employees(id) on update restrict on delete restrict,
    quantity_dispensed integer not null,
    status text not null check (status=btrim(status) and status<>''),
    prepared_at timestamptz not null,
    verified_at timestamptz,
    released_by uuid references employees(id) on update restrict on delete restrict,
    released_role text check (released_role=btrim(released_role) and released_role<>''),
    released_at timestamptz,
    created_at timestamptz not null
);

create table inventory_lots (
    id uuid primary key,
    package_id uuid not null references medication_packages(id) on update restrict on delete restrict,
    lot_number text not null check (lot_number=btrim(lot_number) and lot_number<>''),
    expiration_date date not null,
    units_per_package_snapshot integer not null,
    quantity_on_hand integer not null,
    received_at timestamptz not null
);

create table dispensing_lot_allocations (
    id uuid primary key,
    dispensing_id uuid not null references dispensings(id) on update restrict on delete restrict,
    inventory_lot_id uuid not null references inventory_lots(id) on update restrict on delete restrict,
    quantity_allocated integer not null,
    created_at timestamptz not null
);

create table inventory_transactions (
    id uuid primary key,
    lot_id uuid not null references inventory_lots(id) on update restrict on delete restrict,
    employee_id uuid not null references employees(id) on update restrict on delete restrict,
    allocation_id uuid unique references dispensing_lot_allocations(id) on update restrict on delete restrict,
    transaction_type text not null check (transaction_type=btrim(transaction_type) and transaction_type<>''),
    quantity_change integer not null,
    packages_received integer,
    acquisition_unit_cost numeric(16,6) check (acquisition_unit_cost >= 0 and acquisition_unit_cost <> 'NaN'),
    reason text not null check (reason=btrim(reason) and reason<>''),
    created_at timestamptz not null
);

create table insurance_plans (
    id uuid primary key,
    payer_name text not null check (payer_name=btrim(payer_name) and payer_name<>''),
    plan_name text not null check (plan_name=btrim(plan_name) and plan_name<>''),
    bin text not null check (bin=btrim(bin) and bin<>''),
    pcn text not null check (pcn=btrim(pcn) and pcn<>''),
    group_number text not null check (group_number=btrim(group_number) and group_number<>''),
    is_active boolean not null
);

create table patient_insurance (
    id uuid primary key,
    patient_id uuid not null references patients(id) on update restrict on delete restrict,
    insurance_plan_id uuid not null references insurance_plans(id) on update restrict on delete restrict,
    member_id text not null check (member_id=btrim(member_id) and member_id<>''),
    relationship text not null check (relationship=btrim(relationship) and relationship<>''),
    effective_date date not null,
    termination_date date,
    is_primary boolean not null
);

create table insurance_claims (
    id uuid primary key,
    dispensing_id uuid not null unique references dispensings(id) on update restrict on delete restrict,
    patient_insurance_id uuid not null references patient_insurance(id) on update restrict on delete restrict,
    claim_reference text not null unique check (claim_reference=btrim(claim_reference) and claim_reference<>''),
    created_at timestamptz not null
);

create table insurance_claim_attempts (
    id uuid primary key,
    insurance_claim_id uuid not null references insurance_claims(id) on update restrict on delete restrict,
    attempt_number integer not null,
    submitted_amount numeric(12,2) not null check (submitted_amount >= 0 and submitted_amount <> 'NaN'),
    approved_amount numeric(12,2) not null check (approved_amount >= 0 and approved_amount <> 'NaN'),
    response_status text not null check (response_status=btrim(response_status) and response_status<>''),
    rejection_reason text check (rejection_reason=btrim(rejection_reason) and rejection_reason<>''),
    submitted_at timestamptz not null,
    adjudicated_at timestamptz not null
);

create table invoices (
    id uuid primary key,
    dispensing_id uuid not null unique references dispensings(id) on update restrict on delete restrict,
    gross_amount numeric(12,2) not null check (gross_amount >= 0 and gross_amount <> 'NaN'),
    approved_amount numeric(12,2) not null check (approved_amount >= 0 and approved_amount <> 'NaN'),
    billing_path text not null check (billing_path=btrim(billing_path) and billing_path<>''),
    created_at timestamptz not null
);

create table payments (
    id uuid primary key,
    invoice_id uuid not null references invoices(id) on update restrict on delete restrict,
    employee_id uuid not null references employees(id) on update restrict on delete restrict,
    amount numeric(12,2) not null check (amount >= 0 and amount <> 'NaN'),
    payment_method text not null check (payment_method=btrim(payment_method) and payment_method<>''),
    paid_at timestamptz not null
);

create table payment_adjustments (
    id uuid primary key,
    payment_id uuid not null references payments(id) on update restrict on delete restrict,
    employee_id uuid not null references employees(id) on update restrict on delete restrict,
    adjustment_type text not null check (adjustment_type=btrim(adjustment_type) and adjustment_type<>''),
    amount numeric(12,2) not null check (amount >= 0 and amount <> 'NaN'),
    reason text not null check (reason=btrim(reason) and reason<>''),
    created_at timestamptz not null
);

create table idempotency_records (
    id uuid primary key,
    operation_scope text not null check (operation_scope=btrim(operation_scope) and operation_scope<>''),
    idempotency_key text not null check (idempotency_key=btrim(idempotency_key) and idempotency_key<>''),
    request_hash text not null check (request_hash=btrim(request_hash) and request_hash<>''),
    operation_status text not null check (operation_status=btrim(operation_status) and operation_status<>''),
    response_reference text check (response_reference=btrim(response_reference) and response_reference<>''),
    created_at timestamptz not null,
    completed_at timestamptz
);

create table audit_events (
    id uuid primary key,
    employee_id uuid references employees(id) on update restrict on delete restrict,
    actor_type text not null check (actor_type=btrim(actor_type) and actor_type<>''),
    entity_type text not null check (entity_type=btrim(entity_type) and entity_type<>''),
    entity_id uuid not null,
    action text not null check (action=btrim(action) and action<>''),
    details text check (details=btrim(details) and details<>''),
    occurred_at timestamptz not null
);

alter table employees add check(email=lower(email) and role in ('ADMINISTRATOR','TECHNICIAN','PHARMACIST','CASHIER'));
alter table medications add check(dispensing_unit in ('TABLET','CAPSULE','EACH'));
alter table medication_products add unique(manufacturer,product_code);
alter table medication_packages add check(dispensing_units_per_package>0);
create unique index active_ndc on medication_packages(ndc) where is_active and ndc is not null;
alter table prescriptions add check(quantity_authorized>0 and refills_authorized>=0 and expiration_date>=written_date
  and status in ('ACTIVE','CANCELLED','EXPIRED','EXHAUSTED'));
alter table fill_cycles add unique(prescription_id,cycle_number), add check(cycle_number>=0);
create unique index one_pending on dispensings(fill_cycle_id) where status in ('PREPARED','VERIFIED');
alter table dispensings add check(
 quantity_dispensed>0 and prepared_at>=created_at and status in ('PREPARED','VERIFIED','COMPLETED','VOIDED')
 and ((status in ('PREPARED','VOIDED') and num_nonnulls(verified_by,verified_at,verified_role)=0)
   or (status<>'PREPARED' and num_nonnulls(verified_by,verified_at,verified_role)=3 and verified_role='PHARMACIST' and verified_at>=prepared_at))
 and ((status<>'COMPLETED' and num_nonnulls(released_by,released_at,released_role)=0)
   or (status='COMPLETED' and num_nonnulls(released_by,released_at,released_role)=3 and released_role='PHARMACIST' and released_at>=verified_at)));
alter table inventory_lots add unique(package_id,lot_number), add check(units_per_package_snapshot>0 and quantity_on_hand>=0);
alter table dispensing_lot_allocations add unique(dispensing_id,inventory_lot_id), add check(quantity_allocated>0);
alter table inventory_transactions add check(
 (transaction_type='RECEIPT' and allocation_id is null and quantity_change>0 and packages_received is not null
  and packages_received>0 and acquisition_unit_cost is not null)
 or (packages_received is null and acquisition_unit_cost is null and
 ((transaction_type='ADJUSTMENT' and allocation_id is null and quantity_change<>0)
 or (transaction_type='DISPENSE' and allocation_id is not null and quantity_change<0))));
alter table insurance_plans add unique(bin,pcn,group_number);
alter table patient_insurance add check(termination_date is null or termination_date>=effective_date);
create unique index one_primary on patient_insurance(patient_id) where is_primary;
alter table insurance_claim_attempts add unique(insurance_claim_id,attempt_number),
 add check(attempt_number>0 and approved_amount<=submitted_amount and submitted_at<=adjudicated_at and
 ((response_status='APPROVED' and rejection_reason is null) or
 (response_status='REJECTED' and approved_amount=0 and rejection_reason is not null)));
alter table invoices add check(approved_amount<=gross_amount and
 (billing_path='INSURED' or (billing_path='SELF_PAY' and approved_amount=0)));
alter table payments add check(amount>0 and payment_method in ('CASH','CARD'));
alter table payment_adjustments add check(amount>0 and adjustment_type in ('REFUND','CORRECTION'));
alter table idempotency_records add unique(operation_scope,idempotency_key),
 add check((operation_status='IN_PROGRESS' and completed_at is null and response_reference is null)
 or (operation_status in ('SUCCEEDED','FAILED') and completed_at is not null and completed_at>=created_at and response_reference is not null));
alter table audit_events add check((actor_type='SYSTEM' and employee_id is null) or
 (actor_type='EMPLOYEE' and employee_id is not null));

create index on patients(last_name,first_name);
create index on patients(date_of_birth);
create index on prescribers(license_number);
create index on medications(name);
create index on medication_products(medication_id);
create index on medication_packages(product_id);
create index on medication_packages(ndc);
create index on prescriptions(patient_id,created_at);
create index on prescriptions(status,expiration_date);
create index on prescriptions(prescriber_id);
create index on prescriptions(medication_id);
create index on prescriptions(created_by);
create index on dispensings(fill_cycle_id,status);
create index on dispensings(prepared_by);
create index on dispensings(verified_by);
create index on dispensings(released_by);
create index on inventory_lots(package_id,expiration_date,id);
create index on dispensing_lot_allocations(inventory_lot_id);
create index on inventory_transactions(lot_id,created_at);
create index on inventory_transactions(employee_id);
create index on patient_insurance(patient_id,effective_date);
create index on patient_insurance(insurance_plan_id);
create index on insurance_claims(patient_insurance_id);
create index on payments(invoice_id,paid_at);
create index on payments(employee_id);
create index on payment_adjustments(payment_id,created_at);
create index on payment_adjustments(employee_id);
create index on audit_events(employee_id);
create index on audit_events(entity_type,entity_id,occurred_at);
create index on audit_events(occurred_at);

create function guard_history() returns trigger language plpgsql as $$
begin
 if tg_op in ('DELETE','TRUNCATE') then raise exception 'history protected' using errcode='23514'; end if;
 if tg_op='UPDATE' and (tg_nargs=0 or (to_jsonb(old)-tg_argv) is distinct from (to_jsonb(new)-tg_argv)) then
   raise exception 'immutable columns' using errcode='23514';
 end if;
 case tg_table_name
 when 'prescriptions' then
   if (tg_op='INSERT' and new.status<>'ACTIVE') or
      (tg_op='UPDATE' and (old.status<>'ACTIVE' or new.status='ACTIVE')) then
     raise exception 'invalid authorization transition' using errcode='23514'; end if;
 when 'dispensings' then
   if tg_op='INSERT' then
     if new.status<>'PREPARED' then raise exception 'invalid initial state' using errcode='23514'; end if;
   elsif not ((old.status='PREPARED' and new.status in ('VERIFIED','VOIDED'))
          or (old.status='VERIFIED' and new.status in ('COMPLETED','VOIDED')))
      or (new.status<>'VERIFIED' and (old.verified_by,old.verified_at,old.verified_role)
          is distinct from (new.verified_by,new.verified_at,new.verified_role)) then
     raise exception 'invalid dispensing transition' using errcode='23514'; end if;
 when 'patient_insurance' then
   if tg_op='UPDATE' and old.termination_date is not null and old.termination_date is distinct from new.termination_date then
     raise exception 'immutable termination' using errcode='23514'; end if;
 when 'idempotency_records' then
   if (tg_op='INSERT' and new.operation_status<>'IN_PROGRESS') or
      (tg_op='UPDATE' and (old.operation_status<>'IN_PROGRESS' or new.operation_status='IN_PROGRESS')) then
     raise exception 'invalid retry transition' using errcode='23514'; end if;
 else null;
 end case;
 return new;
end $$;

create function require_outcome() returns trigger language plpgsql as $$
begin
 if exists(select from idempotency_records where id=new.id and operation_status='IN_PROGRESS') then
   raise exception 'unfinished operation' using errcode='23514'; end if;
 return null;
end $$;
create constraint trigger require_final after insert on idempotency_records
 deferrable initially deferred for each row execute function require_outcome();
