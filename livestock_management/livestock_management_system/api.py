import frappe


@frappe.whitelist()  # this makes the function callable from the browser
def log_activity(animal_id, reason, customer=None, selling_price=None):

    # Step 1 — Update the animal's status to reflect what happened (Sold, Dead, etc.)
    animal = frappe.get_doc('Livestock', animal_id)
    animal.status = reason
    animal.save()

    # Step 2 — The animal is leaving the group, so reduce the group count by 1
    animal_group = frappe.get_doc("Animal Group", animal.animal_group)
    animal_group.number_of_animals = (animal_group.number_of_animals or 0) - 1
    animal_group.save()

    # Step 3 — Create an audit record so we have a history of what happened to this animal
    frappe.get_doc({
        'doctype': 'Livestock Record Audit',
        'livestock_id': animal_id,
        'activity': reason,
        'date_of_action': frappe.utils.now(),
        'valuation_rate': animal.closing_valuation_rate,
    }).insert()

    # Step 4 — Record this financially with a Journal Entry
    # When an animal leaves the farm we reverse its value out of the books
    settings = frappe.get_single("Livestock Account Settings")

    jv = frappe.new_doc('Journal Entry')
    jv.voucher_type = 'Journal Entry'
    jv.posting_date = frappe.utils.today()

    # Credit the asset account — the animal is no longer on the farm
    jv.append('accounts', {
        'account': settings.debit_account,
        'debit_in_account_currency': 0,
        'credit_in_account_currency': animal.closing_valuation_rate,
    })

    # Debit the other side to balance the entry
    jv.append('accounts', {
        'account': settings.credit_account,
        'debit_in_account_currency': animal.closing_valuation_rate,
        'credit_in_account_currency': 0,
    })

    jv.save()
    jv.submit()

    # Step 5 — If the animal was sold, also create a Sales Invoice for the customer
    if reason == "Sold":
        si = frappe.get_doc({
            "doctype": "Sales Invoice",
            "customer": customer,
            "posting_date": frappe.utils.today(),
            "items": [{
                "item_name": animal_id,
                "qty": 1,
                # Use the selling price from the dialog, or fall back to closing valuation
                "rate": float(selling_price) if selling_price else animal.closing_valuation_rate,
                # Use the credit account as the income account for this sale
                "income_account": settings.credit_account
            }],
        })
        si.insert()
        si.submit()