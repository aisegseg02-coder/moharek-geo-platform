# Success Partners Section

## Overview
The Success Partners section displays logos and information about companies that trust Moharek for their digital growth.

## Location
The section appears on the homepage (`frontend/index.html`) between the Case Studies and Packages sections.

## How to Add Partner Logos

### 1. Prepare Logo Images
- **Format**: PNG or SVG (recommended for best quality)
- **Size**: 200x80 pixels (or similar aspect ratio)
- **Background**: Transparent or white
- **File naming**: `partner-1.png`, `partner-2.png`, etc.

### 2. Add Logo Files
Place your logo files in: `frontend/partners/`

Example:
```
frontend/partners/
  ├── partner-1.png  (e.g., Company A logo)
  ├── partner-2.png  (e.g., Company B logo)
  ├── partner-3.png  (e.g., Company C logo)
  └── ...
```

### 3. Update Partner Information
Edit `frontend/index.html` and find the partners section. Update each partner card:

```html
<div class="partner-card">
  <div class="partner-logo">
    <img src="/partners/partner-1.png" alt="Company Name">
  </div>
  <div class="partner-info">
    <div class="partner-name">اسم الشركة</div>
    <div class="partner-industry">القطاع</div>
  </div>
</div>
```

### 4. Customize Partner Details

For each partner, update:
- **Image src**: Path to logo file
- **Alt text**: Company name for accessibility
- **partner-name**: Company name in Arabic
- **partner-industry**: Industry/sector in Arabic

## Example Partners

Current placeholders:
1. Partner 1 - التجارة الإلكترونية (E-commerce)
2. Partner 2 - الخدمات المالية (Financial Services)
3. Partner 3 - التكنولوجيا (Technology)
4. Partner 4 - الرعاية الصحية (Healthcare)
5. Partner 5 - التعليم (Education)
6. Partner 6 - العقارات (Real Estate)

## Features

### Visual Effects
- **Hover Animation**: Cards lift up and glow on hover
- **Logo Effect**: Logos change from grayscale to color on hover
- **Responsive Grid**: Automatically adjusts to screen size
- **Fallback**: Shows placeholder if logo image is missing

### Responsive Design
- **Desktop**: 3 columns
- **Tablet**: 2 columns
- **Mobile**: 1 column

## Styling

The section uses the same design system as the rest of the site:
- **Primary Color**: #0F4246 (Dark teal)
- **Accent Color**: #c8f04e (Neon green)
- **Background**: Dark with subtle glow effects
- **Border Radius**: 20px for modern look

## Adding More Partners

To add more than 6 partners, simply duplicate a partner card:

```html
<div class="partner-card">
  <div class="partner-logo">
    <img src="/partners/partner-7.png" alt="New Partner">
  </div>
  <div class="partner-info">
    <div class="partner-name">شريك جديد</div>
    <div class="partner-industry">القطاع</div>
  </div>
</div>
```

The grid will automatically adjust to accommodate more partners.

## Best Practices

1. **Logo Quality**: Use high-resolution logos (at least 200x80px)
2. **Consistent Style**: Try to maintain similar logo styles
3. **File Size**: Optimize images to keep page load fast (<100KB per logo)
4. **Naming**: Use descriptive names for easy management
5. **Backup**: Keep original logo files in a separate folder

## Troubleshooting

### Logo Not Showing?
- Check file path is correct: `/partners/partner-X.png`
- Verify file exists in `frontend/partners/` directory
- Check file permissions (should be readable)
- Clear browser cache

### Logo Looks Distorted?
- Ensure original aspect ratio is maintained
- Use SVG format for scalable graphics
- Check image dimensions match container size

### Hover Effect Not Working?
- Verify CSS is loaded correctly
- Check browser console for errors
- Test in different browsers

## Support

For questions or issues with the partners section, contact the development team.

---

**Last Updated**: 2025-01-19
**Version**: 1.0.0
