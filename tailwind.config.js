// Build-time only. Regenerate assets/tailwind.css after changing classes; see CONTRIBUTING.md.
module.exports = {
    content: ['./index.html', './upgrade.js'],
    darkMode: 'class',
    theme: {
        extend: {
            colors: {
                brand: {
                    purple: '#381565',
                    darkPurple: '#210b3e',
                    lightPurple: '#6a31ab',
                    yellow: '#f2b629',
                    lightYellow: '#fef8e7',
                    accent: '#f2b629'
                }
            },
            fontFamily: {
                cairo: ['Cairo', 'sans-serif'],
                sans: ['Plus Jakarta Sans', 'Cairo', 'sans-serif']
            }
        }
    }
};
