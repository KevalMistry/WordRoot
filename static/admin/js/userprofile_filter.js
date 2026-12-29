(function($) {
    'use strict';
    
    $(document).ready(function() {
        // Function to get selected category IDs
        function getSelectedCategoryIds() {
            var categoryIds = [];
            $('#id_categories_to option').each(function() {
                categoryIds.push($(this).val());
            });
            return categoryIds;
        }
        
        // Function to filter all related items based on selected categories
        function filterRelatedItems() {
            var categoryIds = getSelectedCategoryIds();
            
            if (categoryIds.length === 0) {
                // If no categories selected, hide all items
                $('#id_readings_from, #id_activities_from, #id_grammar_categories_from').find('option').hide();
                return;
            }
            
            // Get all related items for selected categories via AJAX
            var currentUrl = window.location.href;
            var baseUrl = currentUrl.split('/admin/')[0];
            var ajaxUrl = baseUrl + '/admin/core/userprofile/get-readings/';
            
            $.ajax({
                url: ajaxUrl,
                data: {
                    'category_ids': categoryIds.join(',')
                },
                dataType: 'json',
                success: function(data) {
                    // Filter readings
                    filterSelectBox('#id_readings_from', data.readings || []);
                    
                    // Filter activities
                    filterSelectBox('#id_activities_from', data.activities || []);
                    
                    // Filter grammar categories
                    filterSelectBox('#id_grammar_categories_from', data.grammar_categories || []);
                },
                error: function() {
                    // Fallback: filter by category name in option text
                    var selectedCategoryNames = [];
                    $('#id_categories_to option').each(function() {
                        selectedCategoryNames.push($(this).text().trim());
                    });
                    
                    filterSelectBoxByCategoryName('#id_readings_from', selectedCategoryNames);
                    filterSelectBoxByCategoryName('#id_activities_from', selectedCategoryNames);
                    filterSelectBoxByCategoryName('#id_grammar_categories_from', selectedCategoryNames);
                }
            });
        }
        
        // Helper function to filter a select box by allowed IDs
        function filterSelectBox(selector, allowedItems) {
            var $select = $(selector);
            if ($select.length === 0) return;
            
            var allowedIds = [];
            allowedItems.forEach(function(item) {
                allowedIds.push(item.id.toString());
            });
            
            // Hide all options first
            $select.find('option').hide();
            
            // Show only items from selected categories
            $select.find('option').each(function() {
                var $option = $(this);
                var itemId = $option.val();
                if (allowedIds.indexOf(itemId) !== -1) {
                    $option.show();
                }
            });
        }
        
        // Helper function to filter by category name in option text (fallback)
        function filterSelectBoxByCategoryName(selector, selectedCategoryNames) {
            var $select = $(selector);
            if ($select.length === 0) return;
            
            $select.find('option').hide();
            $select.find('option').each(function() {
                var $option = $(this);
                var itemText = $option.text();
                var categoryMatch = itemText.match(/\(([^)]+)\)/);
                
                if (categoryMatch) {
                    var categoryName = categoryMatch[1];
                    if (selectedCategoryNames.indexOf(categoryName) !== -1) {
                        $option.show();
                    }
                }
            });
        }
        
        // Filter items when categories are moved
        function setupCategoryListeners() {
            // Listen for clicks on category selector buttons
            $(document).on('click', '#id_categories_from, #id_categories_to', function() {
                setTimeout(filterRelatedItems, 100);
            });
            
            // Listen for when categories are moved between boxes
            $(document).on('click', 
                '#categories_add_link, #categories_remove_link, #categories_add_all_link, #categories_remove_all_link',
                function() {
                    setTimeout(filterRelatedItems, 300);
                }
            );
        }
        
        setupCategoryListeners();
        
        // Filter on page load if categories are already selected
        setTimeout(function() {
            if (getSelectedCategoryIds().length > 0) {
                filterRelatedItems();
            }
        }, 500);
        
        // Also filter when the page is fully loaded
        $(window).on('load', function() {
            setTimeout(filterRelatedItems, 1000);
        });
    });
})(django.jQuery);

