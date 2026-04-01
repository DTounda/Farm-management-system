// Copyright (c) 2026, lesly and contributors
// For license information, please see license.txt

frappe.ui.form.on('Livestock', {

    // Runs every time the form loads or refreshes
    refresh: function(frm) {

        // Sync the cost summary fields so they always show the latest values
        frm.doc.total_cost_summary_on_treatment = frm.doc.total_treatment_cost;
        frm.doc.total_cost_summary_on_feeding = frm.doc.total_feeding_cost;
        frm.refresh_field('total_cost_summary_on_treatment');
        frm.refresh_field('total_cost_summary_on_feeding');

        // Clear any existing custom buttons before adding them again
        // Without this the Log Activity button would duplicate on every refresh
        frm.clear_custom_buttons();

        // Only show the Log Activity button if the animal is still active
        if (frm.doc.status === 'Active') {
            frm.add_custom_button(__('Log Activity'), function() {

                // Open a dialog asking what happened to this animal
                var d = new frappe.ui.Dialog({
                    title: __('Reason for Termination'),
                    fields: [
                        {
                            fieldname: 'reason',
                            fieldtype: 'Select',
                            label: __('Reason'),
                            options: '\nSold\nDead\nMissing\nSlaughtered',
                            reqd: 1, // makes it mandatory

                            // When the reason changes, show or hide the sale fields
                            onchange: function() {
                                let value = d.get_value('reason');
                                let is_sold = value === 'Sold';
                                d.set_df_property('customer', 'hidden', is_sold ? 0 : 1);
                                d.set_df_property('selling_price', 'hidden', is_sold ? 0 : 1);
                                d.refresh();
                            }
                        },
                        {
                            // Only visible when reason is Sold
                            fieldname: 'customer',
                            fieldtype: 'Link',
                            label: __('Customer'),
                            options: 'Customer',
                            reqd: 1,   // mandatory
                            hidden: 1
                        },
                        {
                            // Pre-filled with the animal's current closing value, read only
                            fieldname: 'selling_price',
                            fieldtype: 'Currency',
                            label: __('Selling Price'),
                            default: frm.doc.closing_valuation_rate,
                            read_only: 1,
                            hidden: 1
                        },
                    ],
                    primary_action_label: __('Submit'),
                    primary_action: function(values) {

                        // Make sure a reason was selected before submitting
                        if (!values.reason) {
                            frappe.msgprint(__('Please select a reason before submitting.'));
                            return;
                        }

                        // If the animal was sold, a customer must be selected
                        if (values.reason === 'Sold' && !values.customer) {
                            frappe.msgprint(__('Please select a customer for a sale.'));
                            return;
                        }

                        // Send the data to the Python API to process everything
                        frappe.call({
                            method: 'livestock_management.livestock_management_system.api.log_activity',
                            args: {
                                animal_id: frm.doc.name,
                                reason: values.reason,
                                customer: values.customer || null,
                                selling_price: values.selling_price || null,
                            },
                            callback: function(r) {
                                d.hide();
                                frm.reload_doc(); // refresh the form to show the new status
                            }
                        });
                    }
                });

                d.show();
            });
        }
    },

    // When the form first loads, set filters so linked fields only show relevant options
    onload: function(frm) {
        frm.set_query('animal_group', function() {
            return { filters: { animal_type: frm.doc.animal_type } };
        });
        frm.set_query('breed', function() {
            return { filters: { animal_type: frm.doc.animal_type } };
        });
    },

    // When the animal type changes, update the filters immediately
    animal_type: function(frm) {
        frm.set_query('animal_group', function() {
            return { filters: { animal_type: frm.doc.animal_type } };
        });
        frm.set_query('breed', function() {
            return { filters: { animal_type: frm.doc.animal_type } };
        });
    },

    // Just before saving, sync the cost summary fields one more time
    before_save: function(frm) {
        frm.doc.total_cost_summary_on_treatment = frm.doc.total_treatment_cost;
        frm.doc.total_cost_summary_on_feeding = frm.doc.total_feeding_cost;
        frm.refresh_field('total_cost_summary_on_treatment');
        frm.refresh_field('total_cost_summary_on_feeding');
    }

});
