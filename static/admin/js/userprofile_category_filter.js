(function($) {
    'use strict';
    
    $(document).ready(function() {
        console.log('UserProfile category filter loaded');
        
        function getSelectedCategoryIds() {
            var categoryIds = [];
            $('#id_categories_to option').each(function() {
                var val = $(this).val();
                if (val) {
                    categoryIds.push(val);
                }
            });
            return categoryIds;
        }
        
        function filterField(fieldName, modelType) {
            var categoryIds = getSelectedCategoryIds();
            var fieldFrom = $('#id_' + fieldName + '_from');
            var fieldTo = $('#id_' + fieldName + '_to');
            
            console.log('Filtering field:', fieldName, 'with categories:', categoryIds);
            
            if (categoryIds.length === 0) {
                // Hide all options if no categories selected
                fieldFrom.find('option').hide();
                return;
            }
            
            // Get items for selected categories via AJAX
            var currentUrl = window.location.href;
            var baseUrl = currentUrl.split('/admin/')[0];
            var ajaxUrl = baseUrl + '/admin/core/userprofile/get-readings/';
            
            $.ajax({
                url: ajaxUrl,
                data: {
                    'category_ids': categoryIds.join(','),
                    'model_type': modelType
                },
                dataType: 'json',
                success: function(data) {
                    console.log('Received data for', fieldName, ':', data);
                    
                    var allowedIds = [];
                    if (data.items && data.items.length > 0) {
                        // Filter items by model type
                        data.items.forEach(function(item) {
                            if (item.model === modelType) {
                                allowedIds.push(item.id.toString());
                            }
                        });
                    }
                    
                    console.log('Allowed IDs for', fieldName, ':', allowedIds);
                    
                    // Hide all options first
                    fieldFrom.find('option').hide();
                    
                    // Show only items from selected categories
                    fieldFrom.find('option').each(function() {
                        var $option = $(this);
                        var itemId = $option.val();
                        if (allowedIds.indexOf(itemId) !== -1) {
                            $option.show();
                        }
                    });
                },
                error: function(xhr, status, error) {
                    console.error('AJAX Error for', fieldName, ':', error);
                    // Fallback: show all if error
                    fieldFrom.find('option').show();
                }
            });
        }
        
        function filterAllFields() {
            console.log('Filtering all fields based on selected categories');
            filterField('readings', 'reading');
            filterField('activities', 'vocabulary');
            filterField('grammar_categories', 'grammar');
        }
        
        // Listen for category changes
        $(document).on('click', 
            '#categories_add_link, #categories_remove_link, #categories_add_all_link, #categories_remove_all_link, .selector-chooseall, .selector-add, .selector-remove, .selector-removeall',
            function() {
                console.log('Category selection changed');
                setTimeout(filterAllFields, 500);
            }
        );
        
        // Manual filter button (if needed)
        if ($('#filter-items-btn').length === 0) {
            $('<button>', {
                type: 'button',
                id: 'filter-items-btn',
                text: '🔄 Filter Items by Selected Categories',
                css: {
                    'padding': '8px 15px',
                    'background': '#417690',
                    'color': 'white',
                    'border': 'none',
                    'border-radius': '4px',
                    'cursor': 'pointer',
                    'margin': '10px 0'
                }
            }).insertAfter('#id_categories_to').parent().parent();
            
            $('#filter-items-btn').on('click', function() {
                console.log('Manual filter button clicked');
                filterAllFields();
            });
        }
        
        // Filter on page load if categories are already selected
        setTimeout(function() {
            var categoryCount = $('#id_categories_to option').length;
            console.log('Page loaded, categories selected:', categoryCount);
            if (categoryCount > 0) {
                filterAllFields();
            }
        }, 1000);
    });
})(django.jQuery);

