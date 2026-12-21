> Historical record only. Follow [current instructions](../../AGENTS.md).

# Citizix SEO Implementation Checklist

Quick reference checklist for implementing SEO improvements.

## Phase 1: Quick Wins ✅ COMPLETED

- [x] JSON-LD structured data (Article, WebSite, Organization schemas)
- [x] HTML/CSS/JS minification enabled
- [x] Image optimization settings configured
- [x] Author schema added to config
- [x] Enhanced sitemap with priorities
- [x] Cleaned 4 high-traffic posts

**Completion Date:** January 29, 2026

---

## Phase 2: Content Optimization

### Featured Images
- [ ] Create static/images/featured/ directory
- [ ] Design category-specific templates (Kubernetes, AWS, Docker, Database, Linux)
- [ ] Create images for top 50 posts
- [ ] Add image field to all post frontmatter
- [ ] Validate all images exist

**Priority:** HIGH | **Estimated Effort:** 20-30 hours

### WordPress Metadata Cleanup
- [ ] Identify all posts with WordPress metadata (~200 posts)
- [ ] Create automated cleanup script
- [ ] Run script on all affected posts
- [ ] Manual review of 10 sample posts
- [ ] Add missing descriptions and keywords
- [ ] Update lastmod dates

**Priority:** HIGH | **Estimated Effort:** 10-15 hours

### Default Category Images
- [ ] Design 10 default category images (1200x630px)
- [ ] Add to static/images/defaults/
- [ ] Update schema.html partial to use category defaults
- [ ] Update Open Graph partial to use category defaults
- [ ] Test fallback logic

**Priority:** MEDIUM | **Estimated Effort:** 3-5 hours

### Internal Linking
- [ ] Create topic clusters document
- [ ] Add 3-5 internal links to top 20 posts
- [ ] Create hub pages for main topics
- [ ] Implement breadcrumbs
- [ ] Audit anchor text usage
- [ ] Add related posts sections

**Priority:** HIGH | **Estimated Effort:** 15-20 hours

### Content Refresh
- [ ] Identify 20 posts needing updates
- [ ] Update software versions and commands
- [ ] Add troubleshooting sections
- [ ] Improve meta descriptions
- [ ] Add FAQ sections where appropriate
- [ ] Update lastmod dates

**Priority:** HIGH | **Estimated Effort:** Ongoing

---

## Phase 3: Performance & Technical SEO

### WebP Images
- [ ] Enable WebP in config.yaml
- [ ] Create image shortcode for responsive images
- [ ] Convert existing images to WebP
- [ ] Implement lazy loading verification
- [ ] Test across browsers

**Priority:** HIGH | **Estimated Effort:** 5-8 hours

### Security Headers
- [ ] Create _headers file for Netlify (or equivalent for your host)
- [ ] Configure X-Frame-Options
- [ ] Configure X-Content-Type-Options
- [ ] Configure Content-Security-Policy
- [ ] Configure HSTS
- [ ] Test headers with securityheaders.com

**Priority:** MEDIUM | **Estimated Effort:** 2-3 hours

### Resource Hints
- [ ] Add DNS prefetch for external resources
- [ ] Add preconnect for critical resources
- [ ] Preload critical CSS
- [ ] Preload critical fonts
- [ ] Test performance improvement

**Priority:** MEDIUM | **Estimated Effort:** 1-2 hours

---

## Phase 4: Advanced Schema & Rich Snippets

### FAQ Schema
- [ ] Create FAQ shortcode
- [ ] Add FAQ styling to theme
- [ ] Identify 20 posts for FAQ sections
- [ ] Write FAQs for each post
- [ ] Test FAQ schema with validator

**Priority:** MEDIUM | **Estimated Effort:** 8-10 hours

### HowTo Schema
- [ ] Create HowTo shortcode
- [ ] Add HowTo styling
- [ ] Identify tutorial posts for HowTo schema
- [ ] Convert 10 tutorials to HowTo format
- [ ] Test HowTo schema

**Priority:** MEDIUM | **Estimated Effort:** 6-8 hours

### Breadcrumb Schema
- [ ] Create breadcrumb partial
- [ ] Add breadcrumb styling
- [ ] Add to article template
- [ ] Test breadcrumb display
- [ ] Validate breadcrumb schema

**Priority:** MEDIUM | **Estimated Effort:** 2-3 hours

### Video Schema
- [ ] Create video shortcode
- [ ] Add video styling
- [ ] Identify posts with video content
- [ ] Implement video schema
- [ ] Test video rich results

**Priority:** LOW | **Estimated Effort:** 3-4 hours

---

## Phase 5: Accessibility & UX

### Accessibility Audit
- [ ] Add ARIA labels to navigation
- [ ] Add ARIA labels to forms
- [ ] Add ARIA labels to interactive elements
- [ ] Audit alt text on all images
- [ ] Verify heading hierarchy
- [ ] Check color contrast ratios
- [ ] Test keyboard navigation
- [ ] Add skip to content link
- [ ] Improve focus indicators

**Priority:** MEDIUM | **Estimated Effort:** 6-8 hours

### Mobile Optimization
- [ ] Run mobile performance audit
- [ ] Implement responsive images
- [ ] Verify touch target sizes (min 44x44px)
- [ ] Test mobile menu functionality
- [ ] Optimize mobile typography

**Priority:** MEDIUM | **Estimated Effort:** 4-6 hours

### Reading Experience
- [ ] Optimize typography (line length, spacing)
- [ ] Enhance table of contents
- [ ] Add code copy buttons
- [ ] Implement reading progress indicator
- [ ] Test on various devices

**Priority:** MEDIUM | **Estimated Effort:** 4-5 hours

---

## Phase 6: Analytics & Monitoring

### Core Web Vitals
- [ ] Add Web Vitals library
- [ ] Configure GTM for Web Vitals events
- [ ] Create GA4 events for metrics
- [ ] Set up monitoring dashboard
- [ ] Configure alerts for degraded metrics

**Priority:** MEDIUM | **Estimated Effort:** 2-3 hours

### Search Console
- [ ] Verify site ownership
- [ ] Submit sitemap
- [ ] Monitor coverage issues
- [ ] Fix crawl errors
- [ ] Monitor structured data
- [ ] Check for manual actions

**Priority:** HIGH | **Estimated Effort:** 1-2 hours (ongoing monitoring)

### Automated Monitoring
- [ ] Set up uptime monitoring (UptimeRobot)
- [ ] Configure Lighthouse CI in GitHub Actions
- [ ] Add broken link checker to CI/CD
- [ ] Set up performance regression alerts
- [ ] Configure error monitoring

**Priority:** MEDIUM | **Estimated Effort:** 3-4 hours

---

## Ongoing Maintenance

### Monthly Tasks
- [ ] Review Google Analytics top 20 posts
- [ ] Check Search Console for errors
- [ ] Update 5 posts with current information
- [ ] Check for broken links
- [ ] Review Core Web Vitals
- [ ] Audit internal linking
- [ ] Add featured images to 5 posts

### Quarterly Tasks
- [ ] Complete category content audit
- [ ] Create 2-3 comprehensive guides
- [ ] Review structured data
- [ ] Update category images
- [ ] Review competitor strategies
- [ ] Update internal linking strategy

### Annual Tasks
- [ ] Complete site-wide audit
- [ ] Major theme update review
- [ ] Security audit
- [ ] Performance review
- [ ] Accessibility audit
- [ ] Backup test
- [ ] Analytics audit

---

## Progress Tracking

### Overall Progress
- Phase 1: ✅ 100% (6/6 tasks)
- Phase 2: ⏳ 0% (0/25 tasks)
- Phase 3: ⏳ 0% (0/9 tasks)
- Phase 4: ⏳ 0% (0/13 tasks)
- Phase 5: ⏳ 0% (0/13 tasks)
- Phase 6: ⏳ 0% (0/10 tasks)

**Total Progress: 7% (6/76 tasks)**

### Next Actions
1. Start with Featured Images (highest impact)
2. Run WordPress cleanup script
3. Create default category images
4. Begin internal linking audit
5. Set up Search Console monitoring

---

## Quick Reference: Priority Matrix

| What | Priority | Impact | When |
|------|----------|--------|------|
| Featured Images | HIGH | HIGH | Now |
| WordPress Cleanup | HIGH | HIGH | Week 1 |
| WebP Images | HIGH | MEDIUM | Week 2 |
| Internal Linking | HIGH | HIGH | Week 3 |
| Content Refresh | HIGH | HIGH | Ongoing |
| Default Images | MEDIUM | MEDIUM | Week 2 |
| Security Headers | MEDIUM | LOW | Week 4 |
| FAQ Schema | MEDIUM | HIGH | Month 2 |
| Search Console | HIGH | LOW | Week 1 |
| Web Vitals | MEDIUM | MEDIUM | Month 2 |

---

## Success Criteria

### 3 Months
- [ ] 50 posts with featured images
- [ ] All WordPress metadata removed
- [ ] 20 posts refreshed
- [ ] FAQ schema on 10 posts
- [ ] Average page load < 3s
- [ ] All Core Web Vitals "Good"

### 6 Months
- [ ] All posts have featured images
- [ ] 100+ posts refreshed
- [ ] Organic traffic +15%
- [ ] 50+ keywords in top 10
- [ ] 10+ featured snippets
- [ ] Average position < 15

### 12 Months
- [ ] Complete site audit done
- [ ] All content current (< 1 year old)
- [ ] Organic traffic +30%
- [ ] 100+ keywords in top 10
- [ ] 25+ featured snippets
- [ ] Domain Authority > 40

---

**Last Updated:** January 29, 2026
**Review This Checklist:** Monthly
