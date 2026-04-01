// Copyright (c) 2026, lesly and contributors
// For license information, please see license.txt

frappe.ui.form.on('Treatment', {

    // Runs every time the form loads or refreshes
    refresh: function(frm) {

        // Show animal_id if Individual, show group_id if Group, hide the other one
        let is_individual = frm.doc.entry_type === 'Individual';
        frm.set_df_property('animal_id', 'hidden', is_individual ? 0 : 1);
        frm.set_df_property('group_id', 'hidden', is_individual ? 1 : 0);
        frm.refresh_field('animal_id');
        frm.refresh_field('group_id');
    },

    // When the form first loads, filter animal_id to only show active animals
    onload: function(frm) {
        frm.set_query('animal_id', function() {
            return {
                filters: { status: 'Active' }
            };
        });
    },

    // When entry type changes, show or hide the right field immediately
    entry_type: function(frm) {
        let is_individual = frm.doc.entry_type === 'Individual';
        frm.set_df_property('animal_id', 'hidden', is_individual ? 0 : 1);
        frm.set_df_property('group_id', 'hidden', is_individual ? 1 : 0);
        frm.refresh_field('animal_id');
        frm.refresh_field('group_id');
    },

    // When quantity changes, recalculate the total cost automatically
    quantity: function(frm) {
        frm.set_value('total_cost', frm.doc.quantity * frm.doc.valuation_rate);
    },

    // When valuation rate changes, recalculate the total cost automatically
    valuation_rate: function(frm) {
        frm.set_value('total_cost', frm.doc.quantity * frm.doc.valuation_rate);
    },

    // When a product is selected, fetch its valuation rate from the Item DocType
    product: function(frm) {
        frappe.db.get_value('Item', frm.doc.product, 'valuation_rate', function(data) {
            frm.set_value('valuation_rate', data.valuation_rate);
        });
    }

});
