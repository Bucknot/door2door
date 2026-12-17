/* Kav Emet — Multimodal Address-to-Address & Stop-to-Stop Empirical Transit Analytics SPA */
(() => {
  const LINE_COLORS = ['#38bdf8', '#f97316', '#a78bfa', '#22c55e', '#f43f5e', '#eab308'];
  const SEG_COLORS = ['#ef4444', '#38bdf8', '#a78bfa', '#f59e0b'];

  const I18N = {
    he: {
      docTitle: 'דלת לדלת / Door2Door — ניתוח תחבורה ציבורית ורכב אמיתי',
      titleHtml: 'דלת לדלת <span class="brand-sep">/</span> <span class="brand-en">Door2Door</span>',
      subtitle: 'ניתוח זמני אמת מדלת לדלת • אוטובוסים (GPS), רכבת קלה, החלפות והשוואה לרכב פרטי',
      langBtn: 'English',
      appsPortal: '⊞ אפליקציות',
      themeToLight: '☀️ מצב בהיר',
      themeToDark: '🌙 מצב כהה',
      refreshGtfs: 'עדכן GTFS',
      statusReady: (stops, cached) => `${stops.toLocaleString()} תחנות • ${cached} ימי-קו במטמון`,
      statusNoGtfs: 'נדרש אינדוקס GTFS',
      tabAddress: '📍 כתובת ← כתובת (מולטי-מודאלי + החלפות)',
      tabStop: '🚏 תחנה ← תחנה (קו ספציפי)',
      btnMapPicker: '🗺️ בחר על המפה',
      pickerHint: 'לחץ על המפה לקביעת נקודת המוצא או היעד:',
      pinOrig: '📍 קבע מוצא (ירוק)',
      pinDest: '🏁 קבע יעד (אדום)',
      bookmarksLabel: 'מסלולים מהירים:',
      recentLabel: '🕒 חיפושים אחרונים:',
      recentClear: 'נקה היסטוריה',
      defAddr1: '🏛️ דיזנגוף סנטר ← אוניברסיטת ת״א (בוקר)',
      defAddr2: '🎓 אוניברסיטת ת״א ← דיזנגוף סנטר (אחה״צ)',
      defStop1: '🚏 קו 8 בוקר (25609 ← 27065)',
      lblOriginAddr: 'כתובת מוצא (רחוב ועיר, מקום או קוד תחנה)',
      lblDestAddr: 'כתובת יעד (רחוב ועיר, מקום או קוד תחנה)',
      phOriginAddr: 'לדוגמה: דיזנגוף 50 תל אביב...',
      phDestAddr: 'לדוגמה: אוניברסיטת תל אביב...',
      lblOriginStop: 'תחנת מוצא (שם, עיר או קוד 5 ספרות)',
      lblDestStop: 'תחנת יעד (שם, עיר או קוד 5 ספרות)',
      phOriginStop: 'לדוגמה: דיזנגוף סנטר או 25609...',
      phDestStop: 'לדוגמה: האוניברסיטה או 27065...',
      kindAddr: 'כתובת',
      kindStop: 'תחנה',
      discoveredTitle: n => `נמצאו ${n} קווים ישירים (בחר עד 4):`,
      discoveredNone: 'לא נמצאו קווים ישירים — נסה להגדיל את הרדיוס או לעבור למצב כתובת←כתובת (עם החלפות).',
      discoveredHint: 'קליק לסימון/ביטול',
      lblMaxWalk: 'מקסימום הליכה לכל קטע (מהמוצא / ליעד)',
      lblAllowTransfers: 'כלול החלפת קו (עד החלפה 1)',
      lblTimedExit: 'יציאה מתוזמנת בזמן אמת (2 ד׳ המתנה)',
      lblRadius: 'רדיוס תחנות סמוכות (הליכה)',
      rad0: 'תחנה מדויקת',
      lblLookback: 'ימי היסטוריה לניתוח',
      lblFetchDows: 'ימי שבוע לניתוח',
      fdowWork: 'א׳–ה׳',
      fetchDowAddedHint: 'נוספו ימים שלא נמשכו עדיין — לחץ ״נתח״ לעדכון',
      lblExcludeHol: 'סנן חגים ישראליים',
      lblIncFri: 'כלול ימי שישי',
      lblWindow: 'חלון שעות נסיעה (מתעדכן מיידית)',
      preMorn: 'שיא בוקר (07:30–08:45)',
      preAft: 'שיא אחה״צ (15:30–17:00)',
      preEarly: 'מוקדם (07:00–07:30)',
      preLate: 'ערב (18:00–19:00)',
      preAll: 'כל היום',
      lblTo: 'עד',
      btnAnalyzeAddr: 'מצא ונתח מסלולים מדלת לדלת',
      btnAnalyzeStop: 'נתח נסיעות אמיתיות',
      btnAnalyzing: 'מנתח נתוני אמת...',
      btnSave: 'שמור מסלול',
      btnExport: 'ייצא HTML אופליין',
      btnExporting: 'מייצא דוח מלא...',
      snapTitle: 'דוח אופליין מלא',
      snapBadge: 'Snapshot',
      snapExported: (x, g) => `יוצא ב-${x}${g ? ` • הניתוח חושב ב-${g}` : ''}`,
      snapFiltersTitle: 'מסננים אינטראקטיביים',
      snapFiltersHint: 'כל השינויים כאן מחושבים מחדש מתוך הנתונים המוטמעים בקובץ — ללא שרת',
      snapOptsTitle: 'כל האפשרויות שנותחו',
      snapNote: 'הקובץ כולל את כל הנתונים: כל האפשרויות, כל הנסיעות המדודות, התקדמות GPS תחנה-אחר-תחנה, השוואה לרכב ולוחות זמנים. המפה דורשת חיבור לאינטרנט.',
      btnPrint: '🖨️ הדפס / PDF',
      btnCsv: '⬇️ הורד CSV (כל הנסיעות)',
      btnJson: '⬇️ הורד JSON',
      optMode: 'סוג ניתוח',
      modeAddr: 'כתובת ← כתובת (רב-אמצעי)',
      modeStop: 'תחנה ← תחנה',
      optOrigin: 'מוצא',
      optDest: 'יעד',
      optStraight: 'מרחק אווירי',
      optMaxWalk: 'הליכה מקסימלית לכל קטע',
      optTransfers: 'החלפות מותרות',
      optRadius: 'רדיוס תחנות סמוכות',
      optRadiusExact: 'תחנה מדויקת',
      optLines: 'קווים שנבחרו',
      optLinesSub: n => `${n} קווים ישירים זמינים`,
      optLookback: 'תקופת ניתוח',
      optLookbackVal: n => `${n} ימים`,
      optDaysOfWeek: 'ימי שבוע שנותחו',
      optActiveDays: 'סינון ימים פעיל',
      optFriday: 'כולל ימי שישי',
      optHolidays: 'החרגת חגים',
      optHolidaysSkipped: n => `${n} ימי חג הוחרגו`,
      optServerWindow: 'חלון זמן מקורי',
      optServerWindowSub: 'חלון הזמן שנבחר בעת הרצת הניתוח',
      optCount: 'אפשרויות שנותחו',
      optCar: 'השוואה לרכב פרטי',
      optCarNone: 'לא זמין',
      optElapsed: 'זמן חישוב',
      optGpsEmbedded: 'נסיעות GPS מוטמעות',
      optGpsEmbeddedVal: n => `${n} נסיעות עם פירוט תחנות`,
      yes: 'כן',
      no: 'לא',
      colOption: 'אפשרות',
      colGrade: 'ציון',
      colMean: 'ממוצע',
      colMedian: 'חציון',
      colP90: 'P90',
      colTrips: 'נסיעות',
      colWalk: 'הליכה',
      colSched: 'לו״ז',
      colSource: 'מקור',
      ctaHintAddr: 'מוצא אוטובוסים ישירים, רכבת קלה/ישראל והחלפות — ומריץ עליהם סימולציית GPS אמיתית.',
      ctaHintStop: 'משיכה ראשונה ~10–20 שניות לקו; משיכות חוזרות מיידיות מהמטמון המקומי.',
      progressAddrTitle: 'מאתר מסלולים ומריץ אבחון GPS אמיתי מדלת לדלת...',
      progressStopTitle: 'שואב ומעבד נתוני GPS אמיתיים מ-OpenBus Stride...',
      progressGtfsTitle: 'מוריד ומאנדקס נתוני GTFS ממשרד התחבורה...',
      loadingFor: (orig, dest) => `מנתח מסלולים חדשים: ${orig} ← ${dest}`,
      loadingSub: 'הנתונים הקודמים הוסרו — שואב לוחות זמנים, הליכות ודגימות GPS אמיתיות עבור החיפוש החדש...',
      leaderTitleAddr: 'השוואת אפשרויות מדלת לדלת — מה הכי מהיר ואמין באמת?',
      leaderTitleStop: 'השוואת קווים ישירים — איזה קו מנצח?',
      leaderNote: 'לחץ על כרטיס מסלול לניתוח העומק המלא שלו',
      winnerTag: 'הכי מהיר מדלת לדלת',
      srcGps: 'GPS אמיתי',
      srcRail: 'מסילה ייעודית (לו״ז)',
      srcHybrid: 'היברידי GPS + מסילה',
      srcFallback: 'לו״ז בלבד (אין GPS)',
      srcPartialFallback: 'חלקי: GPS + לו״ז בלבד',
      fallbackWarnFull: '⚠️ <strong>אין נתוני GPS אמיתיים לקו זה בימים ובתאריכים שנבחרו</strong> (ייתכן שהקו חדש, החליף מפעיל לאחרונה, או לא פעל בימים אלו). כל הנסיעות המוצגות הן הערכת לוח זמנים רשמי (GTFS) בלבד ואינן משקפות פקקים אמיתיים.',
      fallbackWarnPartial: '⚠️ <strong>חלק ממקטעי המסלול חסרים נתוני GPS אמיתיים</strong> בימים שנבחרו ומוערכים לפי לוח זמנים רשמי (GTFS) בלבד.',
      segInsightFallback: '<strong>אין דגימות GPS למקטעים:</strong> מוצגת הערכת לוח זמנים רשמי בלבד — לא ניתן לזהות צווארי בקבוק אמיתיים.',
      mStopsFallbackNote: 'אין נתוני GPS אמיתיים לנסיעה זו — הנתונים חושבו מהערכת לוח זמנים (GTFS) בלבד.',
      directTag: 'ישיר',
      transferTag: 'החלפה 1',
      doorToDoor: 'מדלת לדלת',
      rideAvg: 'נסיעה נטו',
      p90Short: 'אחוזון 90',
      ghostShort: 'רפאים',
      walkShort: 'הליכה',
      transferWaitShort: 'המתנת החלפה',
      headwayShort: 'תדירות',
      everyMin: m => `כל ${m} דק׳`,
      walkToStopStep: (m, dist) => `הליכה לתחנה ${m} ד׳ (${dist}m)`,
      walkToDestStep: (m, dist) => `הליכה ליעד ${m} ד׳ (${dist}m)`,
      waitGpsStep: (w, gap) => `המתנה בתחנה ~${w} ד׳ <span class="j-wait-tag">(חציון GPS · כל ${gap} ד׳)</span>`,
      waitSchedStep: (w, hw) => `המתנה בתחנה ~${w} ד׳ <span class="j-wait-tag">(תדירות לו״ז${hw ? ` · כל ${hw} ד׳` : ''})</span>`,
      waitTimedStep: () => `המתנה מתוזמנת 2.0 ד׳ <span class="j-wait-tag">(יציאה לפי זמן אמת)</span>`,
      waitTipGps: (stop, win, w, gapMed, gapMax, n, schedW, schedHw) =>
        `<strong>חישוב המתנה בתחנה (${stop})</strong><br/>` +
        `טווח שעות: <span class="ltr">${win}</span><br/>` +
        `חציון המתנה בפועל (GPS): <b>${w} דק׳</b><br/>` +
        `מרווח חציוני בין אוטובוסים: <b>${gapMed} דק׳</b> (מקס׳ ${gapMax} ד׳ · ${n} מרווחים)<br/>` +
        `לעומת תכנון לו״ז: ${schedW} ד׳ (כל ${schedHw ?? '—'} ד׳)<br/>` +
        `<span style="color:#94a3b8">מניח הגעה אקראית לתחנה; סמן ״יציאה מתוזמנת״ אם אתה בודק מיקום אוטובוס לפני היציאה.</span>`,
      waitTipSched: (stop, win, w, hw) =>
        `<strong>חישוב המתנה בתחנה (${stop})</strong><br/>` +
        `טווח שעות: <span class="ltr">${win}</span><br/>` +
        `מבוסס על חצי תדירות לו״ז GTFS: <b>${w} דק׳</b> (כל ${hw ?? '—'} ד׳)<br/>` +
        `<span style="color:#94a3b8">סמן ״יציאה מתוזמנת״ אם אתה יוצא לפי לוח/אפליקציית זמן אמת.</span>`,
      waitTipTimed: (stop, realW, gapMed) =>
        `<strong>מצב יציאה מתוזמנת פעיל (2.0 דק׳)</strong><br/>` +
        `תחנה: ${stop}<br/>` +
        `מניח בדיקת זמן אמת לפני היציאה מהבית (חוסך ~${Math.max(0, realW - 2).toFixed(1)} ד׳ לעומת חציון הגעה אקראית ${realW} ד׳${gapMed ? `, מרווח ${gapMed} ד׳` : ''}).`,
      transferStep: (hub, w, risk) => `החלפה ב${hub}: ${w} ד׳ בפועל${risk !== null ? ` (${risk}% סיכון פספוס)` : ''}`,
      lblDowFilter: 'סינון כל התוצאות והחישובים לפי ימי שבוע:',
      dowTipHint: 'קליק לסינון • קליק כפול ליום בודד',
      dowUnfetchedTip: 'לא נכלל בשאילתה — בחר יום זה למעלה ולחץ ״נתח״',
      dowFilteredSummary: (n, tot, daysStr) => `${n}/${tot} ימים (${daysStr})`,
      dowShort: { ALL: 'הכל', Sun: 'א׳', Mon: 'ב׳', Tue: 'ג׳', Wed: 'ד׳', Thu: 'ה׳', Fri: 'ו׳' },
      dowFull: { Sun: 'ראשון', Mon: 'שני', Tue: 'שלישי', Wed: 'רביעי', Thu: 'חמישי', Fri: 'שישי' },
      minUnit: 'דק׳',
      minShort: 'ד׳',
      kpiD2dAvg: 'ממוצע מדלת לדלת',
      kpiAvg: 'זמן נסיעה ממוצע',
      kpiMed: 'חציון (טיפוסי)',
      kpiIqr: (a, b) => `50% מהימים: ${a}–${b} דק׳`,
      kpiP90: 'אחוזון 90 (תקציב בטוח)',
      kpiP90Sub: '9 מתוך 10 ימים תגיע בזמן זה',
      kpiGrade: 'ציון אמינות',
      kpiGradeSub: (e, p, s) => `ביצוע ${e} • יציבות ${p} • לו״ז ${s}`,
      kpiGhost: 'אוטובוסי רפאים',
      kpiGhostSub: (exec, plan, delay) => `${exec}/${plan} יצאו לפועל${delay !== null ? ` • איחור מוצא ${delay >= 0 ? '+' : ''}${delay} ד׳` : ''}`,
      kpiTransfer: 'המתנת החלפה בפועל',
      kpiTransferSub: (p90, risk) => `אחוזון 90: ${p90} ד׳${risk !== null ? ` • סיכון המתנה ארוכה: ${risk}%` : ''}`,
      kpiOverrun: s => `פער מול לו״ז (${s} דק׳)`,
      kpiOverrunSub: p => `${p >= 0 ? '+' : ''}${p}% מהתכנון הרשמי`,
      optTitle: 'אופטימיזציית שעת יציאה — מתי הכי כדאי לצאת?',
      optSavings: (win, save, avg, p90) => `יציאה בחלון <strong>${win}</strong> חוסכת בממוצע <strong>${save} דקות</strong> (ממוצע ${avg} דק׳, אחוזון 90: ${p90} דק׳).`,
      optAlreadyBest: avg => `החלון שבחרת הוא כבר מהמהירים ביותר בטווח הקרוב (ממוצע ${avg} דק׳).`,
      hourlyTitleAddr: 'פרופיל מדלת לדלת לפי שעה — השוואת כל המסלולים (06:00–21:00)',
      hourlyTitleStop: 'פרופיל זמני נסיעה שעתי (06:00–21:00) מול הלו״ז הרשמי',
      hourlyNote: 'עמוד על הנקודות לפרטים • מושפע מסינון הימים',
      gtfsLine: s => `מתוכנן (${s} דק׳)`,
      segTitle: 'פירוק מקטעים וצווארי בקבוק',
      segNote: 'חלון נבחר מול שעות שפל (11:00–14:00)',
      segRowSel: 'חלון נבחר',
      segRowOff: 'שפל (11–14)',
      segInsightPeak: (seg, cur, off, diff) => `<strong>צוואר הבקבוק המרכזי:</strong> <b>${seg}</b> לוקח <b>${cur} דק׳</b> לעומת ${off} דק׳ בשפל (<strong>+${diff} דק׳</strong>).`,
      segInsightSmooth: '<strong>תנועה זורמת:</strong> זמני המקטעים דומים או מהירים משעות השפל.',
      segInsightRail: '<strong>מסילה ייעודית:</strong> רכבת/רק״ל אינם תלויים בפקקי כביש — זמן הנסיעה יציב לאורך כל היום.',
      mapTitle: 'מפת מסלול (הליכה + עומסים + החלפה)',
      mapNote: 'מקווקו = הליכה • ירוק/כתום/אדום = עומס אוטובוס • סגול = רק״ל/רכבת',
      halfTitle: 'חלונות של 30 דקות סביב השעות שנבחרו',
      halfNote: 'עמודה = ממוצע • קו עליון = אחוזון 90',
      histTitle: 'התפלגות זמני הגעה (בחלון שנבחר)',
      histNote: 'קבוצות של 2 דקות',
      dowTitle: 'השוואה לפי ימי השבוע',
      dowNote: 'עמודה = ממוצע • נקודה = חציון • קו = אחוזון 90 • קליק על עמודה לסינון',
      schedTitle: 'לוח יציאות מתוכנן מול GPS בפועל (מקטע ראשון)',
      schedLegend: 'מתוכנן → חציון GPS בפועל (עמוד על שעה לצפייה בימים אחרונים)',
      schedWinLbl: 'יציאות בחלון השעות שנבחר:',
      schedAllLbl: 'כל היציאות ביום חול:',
      schedAllLblFri: 'כל היציאות ביום שישי:',
      schedTip: (plan, medAct, delay, p90Act, n, recent) =>
        `<strong>יציאה מתוכננת: ${plan}</strong><br/>` +
        `חציון הגעה בפועל (GPS): <b>${medAct}</b> (${delay >= 0 ? '+' : ''}${delay} ד׳)<br/>` +
        `אחוזון 90 בפועל: <b>${p90Act}</b> • נמדד ב-${n} ימים<br/>` +
        `<div style="margin-top:5px;border-top:1px solid #334155;padding-top:4px;font-size:11.5px;color:#cbd5e1">` +
        `ימים אחרונים:<br/>${recent.join('<br/>')}</div>`,
      tableTitle: n => `סייר נסיעות מדודות (${n} נסיעות)`,
      tableNote: 'לחץ על כותרת עמודה למיון • לחץ על שורה לצפייה בפרטי הנסיעה המלאים',
      thDate: 'תאריך', thDay: 'יום', thOrigin: 'יציאה', thDest: 'הגעה', thDur: 'סה״כ', thVs: 'מול לו״ז', thSegs: 'מקטעים (דק׳)',
      modalTitle: (label, date) => `פרטי נסיעה — ${label} (${date})`,
      modalSub: (dow, dep, arr) => `יום ${dow} • נסיעה ${dep} ← ${arr}`,
      mKpiTotal: 'זמן נסיעה כולל',
      mKpiFasterThan: p => `מהירה מ-${p}% מהנסיעות בחלון`,
      mKpiVsMed: 'מול חציון החלון',
      mKpiMedSub: m => `חציון החלון: ${m} דק׳`,
      mKpiVsSched: 'מול לו״ז רשמי',
      mKpiSchedSub: s => `מתוכנן: ${s} דק׳`,
      mKpiBreak: 'הרכב הנסיעה',
      mBreakDirect: (r, w, wt) => `נסיעה ${r}ד׳ • הליכה ${w}ד׳ • המתנה ${wt}ד׳`,
      mBreakTrans: (r, tw, w) => `נסיעה ${r}ד׳ • החלפה ${tw}ד׳ • הליכה ${w}ד׳`,
      mBreakStop: (r, s) => `זמן נסיעה ${r}ד׳ • לו״ז ${s}ד׳`,
      mTimelineTitle: 'ציר זמן מלא מדלת לדלת',
      mLeaveOrig: 'יציאה מהמוצא',
      mWalkToStop: (d, stop) => `הליכה ${d} מ׳ אל ${stop}`,
      mWaitStop: 'המתנה בתחנה',
      mWaitTimedSub: 'יציאה מתוזמנת עם אפליקציה (2.0 דק׳)',
      mWaitGpsSub: gap => `חציון המתנה בפועל לפי GPS (תדירות כל ${gap} דק׳)`,
      mWaitSchedSub: hw => `הערכה לפי לו״ז GTFS${hw ? ` (כל ${hw} דק׳)` : ''}`,
      mBoardAt: (stop, code) => `עלייה ב-${stop} (#${code})`,
      mAlightAt: (stop, code) => `ירידה ב-${stop} (#${code})`,
      mTransferAt: hub => `החלפה ב-${hub}`,
      mTransferSub: (arr, dep, wm) => `הגעה ${arr} ← עלייה ${dep}${wm > 20 ? ` • הליכה ${wm} מ׳` : ''}`,
      mWalkToDest: (d, dest) => `הליכה ${d} מ׳ אל ${dest}`,
      mArriveDest: 'הגעה ליעד',
      mSegCmpTitle: 'השוואת מקטעים — נסיעה זו מול ממוצע החלון',
      mSegAvgLbl: a => `ממוצע ${a}ד׳`,
      mStopsTitle: (line, agency) => `התקדמות GPS תחנה-אחר-תחנה — קו ${line} (${agency})`,
      mVehicleBadge: v => `רכב #${v}`,
      mStopsLoading: 'טוען נתוני GPS תחנה-אחר-תחנה מהמטמון המקומי...',
      mStopsRailNote: 'רכבת קלה / רכבת ישראל פועלת במסלול ייעודי (לוח זמנים GTFS ללא דגימות GPS לכביש).',
      mStopsUnavailable: 'נתוני תחנה-אחר-תחנה אינם זמינים לנסיעה זו.',
      mThSeq: '#', mThStop: 'תחנה', mThActTime: 'GPS בפועל', mThElapsed: 'מצטבר', mThStep: 'מקטע', mThSched: 'לו״ז', mThDelay: 'עיכוב',
      mGpsAcc: m => `דיוק ${m}מ׳`,
      meanLbl: 'ממוצע', medLbl: 'חציון', p90Lbl: 'אחוזון 90', tripsLbl: 'נסיעות',
      noData: 'אין מספיק נתונים בחלון שנבחר',
      noItins: 'לא נמצאו מסלולים בטווח ההליכה שנבחר — נסה להגדיל עד 800 מטר.',
      unconfirmedHint: 'בחר מהרשימה או לחץ ניתוח לאיתור אוטומטי...',
      placeNotFound: q => `לא נמצאה כתובת או תחנה עבור "${q}" — נסה לדייק שם רחוב ועיר.`,
      savePrompt: 'שם למסלול השמור:',
      footSource: 'מקור: נתוני GPS (SIRI) ו-GTFS של משרד התחבורה (OpenBus Stride), Google Routes, GovMap ו-OpenStreetMap',
      footHint: 'דלת לדלת / Door2Door — ניתוח אמפירי מלא מדלת לדלת עם מטמון SQLite מקומי',
      lineWord: 'קו',
      skippedHol: n => `סוננו ${n} ימי חג`,
      trLeg1: 'נסיעה 1', trWait: 'החלפה בפועל', trLeg2: 'נסיעה 2',
      carTitle: 'השוואה לרכב פרטי',
      carSourceGoogle: 'Google Routes (תנועה + Waze)',
      carSourceTag: 'תנועה היסטורית (TomTom)',
      carSourceFallback: 'TomTom (גיבוי)',
      carDowBaseline: 'ממוצע יום חול',
      carDowExact: days => `תנועת ${days}`,
      carLoadDowOne: day => `🔄 טען פקקי יום ${day}`,
      carLoadDowMulti: '🔄 טען פקקים לימים שנבחרו',
      carLoadingDow: 'טוען פקקי יום...',
      carFreeFlow: (f, d) => `כביש פנוי: ${f} ד׳ (${d > 0.4 ? `+${d} ד׳ פקקים` : 'ללא פקקים'})`,
      carRangeSub: (typ, pess) => `טיפוסי ${typ} ד׳ • תרחיש פקקים כבד ${pess} ד׳`,
      carDist: km => `${km} ק״מ נסיעה`,
      carParkLbl: 'חניה:',
      carVerdictTransitWins: (m, hasWorst) => hasWorst ? `🚌 תח״צ מהיר ב-${m} ד׳ משיא הפקקים ברכב!` : `🚌 תח״צ מהיר ב-${m} ד׳ מרכב!`,
      carVerdictCarWins: (m, hasWorst) => hasWorst ? `🚗 רכב מהיר ב-${m} ד׳ (גם בשיא פקקים)` : `🚗 רכב מהיר ב-${m} ד׳`,
      carVerdictTie: hasWorst => hasWorst ? '⚖️ זמן דומה לשיא פקקים ברכב (±2 ד׳)' : '⚖️ זמן דומה לרכב (±2 ד׳)',
      carVerdictP90: (p90, txt) => `מול P90 (${p90} ד׳): ${txt}`,
      carVerdictTip: (trAvg, trP90, carTyp, carWorst) =>
        `השוואה מול רכב: תח״צ ממוצע ${trAvg} ד׳ (P90: ${trP90} ד׳) • רכב טיפוסי ${carTyp} ד׳${carWorst ? ` • רכב שיא פקקים ${carWorst} ד׳` : ''}`,
      carChartLbl: p => `🚗 רכב פרטי (היסטורי${p > 0 ? ` +${p}ד׳ חניה` : ''})`,
      carChartLblRange: p => `🚗 רכב (Google טיפוסי–עומס כבד${p > 0 ? ` +${p}ד׳ חניה` : ''})`,
      carTip: (h, tot, pess, free, del, km, park, prov) =>
        `<strong>🚗 רכב פרטי (${String(h).padStart(2, '0')}:00)</strong><br/>` +
        (pess ? `טווח צפוי: <b>${tot}–${pess} דק׳</b>${park > 0 ? ` (כולל ${park}ד׳ חניה)` : ''}<br/>` : `זמן נסיעה היסטורי: <b>${tot} דק׳</b>${park > 0 ? ` (כולל ${park}ד׳ חניה)` : ''}<br/>`) +
        `כביש פנוי: ${free} דק׳ • עיכוב פקקים טיפוסי: <b>+${del} דק׳</b><br/>` +
        `מרחק נהיגה: ${km} ק״מ (${prov === 'google_routes' ? 'Google Routes' : 'TomTom'})`,
      btnCarMapShow: '🚗 הצג מסלול רכב',
      btnCarMapHide: '🚗 הסתר מסלול רכב',
      carMapTip: (m, km) => `🚗 מסלול רכב (${km} ק״מ • ~${m} ד׳ בחלון שנבחר)`,
    },
    en: {
      docTitle: 'Door2Door / דלת לדלת — Empirical Transit & Car Analytics',
      titleHtml: '<span class="brand-en">Door2Door</span> <span class="brand-sep">/</span> דלת לדלת',
      subtitle: 'Real Door-to-Door Commute Analytics • Bus GPS, Light Rail, Transfers & Car Traffic',
      langBtn: 'עברית',
      appsPortal: '⊞ Apps',
      themeToLight: '☀️ Light Mode',
      themeToDark: '🌙 Dark Mode',
      refreshGtfs: 'Refresh GTFS',
      statusReady: (stops, cached) => `${stops.toLocaleString()} stops • ${cached} route-days cached`,
      statusNoGtfs: 'GTFS index needed',
      tabAddress: '📍 Address → Address (Multimodal + Transfers)',
      tabStop: '🚏 Stop → Stop (Specific Line)',
      btnMapPicker: '🗺️ Pick on Map',
      pickerHint: 'Click the map to drop Origin or Destination pins:',
      pinOrig: '📍 Set Origin (Green)',
      pinDest: '🏁 Set Destination (Red)',
      bookmarksLabel: 'Quick Commutes:',
      recentLabel: '🕒 Recent Searches:',
      recentClear: 'Clear',
      defAddr1: '🏛️ Dizengoff Center → Tel Aviv Univ. (Morning)',
      defAddr2: '🎓 Tel Aviv Univ. → Dizengoff Center (Afternoon)',
      defStop1: '🚏 Line 8 Morning (25609 → 27065)',
      lblOriginAddr: 'Origin Address (street & city, landmark, or stop code)',
      lblDestAddr: 'Destination Address (street & city, landmark, or stop code)',
      phOriginAddr: 'e.g., Dizengoff 50 Tel Aviv...',
      phDestAddr: 'e.g., Tel Aviv University...',
      lblOriginStop: 'Origin Stop (name, city, or 5-digit code)',
      lblDestStop: 'Destination Stop (name, city, or 5-digit code)',
      phOriginStop: 'e.g., Dizengoff Center or 25609...',
      phDestStop: 'e.g., Tel Aviv University or 27065...',
      kindAddr: 'Address',
      kindStop: 'Stop',
      discoveredTitle: n => `Found ${n} direct lines (pick up to 4):`,
      discoveredNone: 'No direct lines found — increase walking radius or switch to Address → Address mode (supports transfers).',
      discoveredHint: 'Click to toggle lines',
      lblMaxWalk: 'Max Walk per Leg (from origin / to dest)',
      lblAllowTransfers: 'Include 1-Transfer Options',
      lblTimedExit: 'Timed exit via live app (2m wait)',
      lblRadius: 'Nearby Stops Radius',
      rad0: 'Exact Stop',
      lblLookback: 'Historical Days',
      lblFetchDows: 'Days of Week to Analyze',
      fdowWork: 'Sun–Thu',
      fetchDowAddedHint: 'Added days not in current results — click Analyze to fetch',
      lblExcludeHol: 'Exclude Israeli Holidays',
      lblIncFri: 'Include Fridays',
      lblWindow: 'Target Time Window (live filter)',
      preMorn: 'Morning Rush (07:30–08:45)',
      preAft: 'Afternoon Rush (15:30–17:00)',
      preEarly: 'Early Bird (07:00–07:30)',
      preLate: 'Evening (18:00–19:00)',
      preAll: 'All Day',
      lblTo: 'to',
      btnAnalyzeAddr: 'Find & Analyze Door-to-Door Routes',
      btnAnalyzeStop: 'Analyze Real Trips',
      btnAnalyzing: 'Analyzing Real Telemetry...',
      btnSave: 'Save Commute',
      btnExport: 'Export Offline HTML',
      btnExporting: 'Exporting full report...',
      snapTitle: 'Full Offline Report',
      snapBadge: 'Snapshot',
      snapExported: (x, g) => `Exported ${x}${g ? ` • analysis computed ${g}` : ''}`,
      snapFiltersTitle: 'Interactive filters',
      snapFiltersHint: 'Every change here is recomputed from the data embedded in this file — no server needed',
      snapOptsTitle: 'All analyzed options',
      snapNote: 'This file contains the complete dataset: every option, every measured trip, stop-by-stop GPS progressions, car benchmark and schedules. The basemap requires an internet connection.',
      btnPrint: '🖨️ Print / PDF',
      btnCsv: '⬇️ Download CSV (all trips)',
      btnJson: '⬇️ Download JSON',
      optMode: 'Analysis type',
      modeAddr: 'Address → Address (multimodal)',
      modeStop: 'Stop → Stop',
      optOrigin: 'Origin',
      optDest: 'Destination',
      optStraight: 'Straight-line distance',
      optMaxWalk: 'Max walk per leg',
      optTransfers: 'Transfers allowed',
      optRadius: 'Nearby-stop radius',
      optRadiusExact: 'Exact stop',
      optLines: 'Selected lines',
      optLinesSub: n => `${n} direct lines available`,
      optLookback: 'Lookback period',
      optLookbackVal: n => `${n} days`,
      optDaysOfWeek: 'Days of week analyzed',
      optActiveDays: 'Active day filter',
      optFriday: 'Fridays included',
      optHolidays: 'Holidays excluded',
      optHolidaysSkipped: n => `${n} holiday days skipped`,
      optServerWindow: 'Original time window',
      optServerWindowSub: 'Window selected when the analysis was run',
      optCount: 'Options analyzed',
      optCar: 'Private car benchmark',
      optCarNone: 'Not available',
      optElapsed: 'Compute time',
      optGpsEmbedded: 'Embedded GPS rides',
      optGpsEmbeddedVal: n => `${n} rides with stop-by-stop detail`,
      yes: 'Yes',
      no: 'No',
      colOption: 'Option',
      colGrade: 'Grade',
      colMean: 'Mean',
      colMedian: 'Median',
      colP90: 'P90',
      colTrips: 'Trips',
      colWalk: 'Walk',
      colSched: 'Sched.',
      colSource: 'Source',
      ctaHintAddr: 'Discovers direct buses, Light Rail/Train, and 1-transfer options — then runs real GPS & transfer simulations.',
      ctaHintStop: 'Cold fetch ~10–20s per line; warm queries load instantaneously from SQLite cache.',
      progressAddrTitle: 'Discovering routes & running empirical door-to-door diagnostics...',
      progressStopTitle: 'Fetching & interpolating real GPS telemetry from OpenBus Stride...',
      progressGtfsTitle: 'Downloading & indexing official MOT GTFS archive...',
      loadingFor: (orig, dest) => `Analyzing new search: ${orig} → ${dest}`,
      loadingSub: 'Previous results cleared — fetching routes, walking legs, and real GPS telemetry for your new search...',
      leaderTitleAddr: 'Door-to-Door Comparison — Which Option Truly Wins?',
      leaderTitleStop: 'Direct Lines Comparison — Which Line Wins?',
      leaderNote: 'Click a card to inspect full empirical diagnostics',
      winnerTag: 'Fastest Door-to-Door',
      srcGps: 'Measured GPS',
      srcRail: 'Dedicated Track (GTFS)',
      srcHybrid: 'Hybrid GPS + Rail',
      srcFallback: 'Timetable Only (No GPS)',
      srcPartialFallback: 'Partial GPS + Timetable',
      fallbackWarnFull: '⚠️ <strong>No real SIRI GPS data was found for this bus line on the selected dates/days</strong> (the line may be new, recently changed operator, or had no coverage on these days). All rides shown are static GTFS timetable estimates only and do not reflect real traffic.',
      fallbackWarnPartial: '⚠️ <strong>One leg of this itinerary has no SIRI GPS data</strong> on the selected days and falls back to static GTFS timetable estimates.',
      segInsightFallback: '<strong>No GPS segment data:</strong> Times shown are static GTFS timetable estimates only — real bottlenecks cannot be measured.',
      mStopsFallbackNote: 'No real GPS telemetry is available for this ride — times are static GTFS timetable estimates only.',
      directTag: 'Direct',
      transferTag: '1 Transfer',
      doorToDoor: 'Door-to-Door',
      rideAvg: 'In-Vehicle',
      p90Short: 'P90 Safe',
      ghostShort: 'Ghost',
      walkShort: 'Walk',
      transferWaitShort: 'Transfer Wait',
      headwayShort: 'Headway',
      everyMin: m => `every ${m}m`,
      walkToStopStep: (m, dist) => `Walk to stop ${m}m (${dist}m)`,
      walkToDestStep: (m, dist) => `Walk to dest ${m}m (${dist}m)`,
      waitGpsStep: (w, gap) => `Wait at stop ~${w}m <span class="j-wait-tag">(GPS median · every ${gap}m)</span>`,
      waitSchedStep: (w, hw) => `Wait at stop ~${w}m <span class="j-wait-tag">(sched${hw ? ` · every ${hw}m` : ''})</span>`,
      waitTimedStep: () => `Timed exit wait 2.0m <span class="j-wait-tag">(live tracker)</span>`,
      waitTipGps: (stop, win, w, gapMed, gapMax, n, schedW, schedHw) =>
        `<strong>Stop Wait Breakdown (${stop})</strong><br/>` +
        `Window: <span class="ltr">${win}</span><br/>` +
        `Actual GPS median wait: <b>${w} min</b><br/>` +
        `Actual median gap between buses: <b>${gapMed}m</b> (max ${gapMax}m · ${n} gaps)<br/>` +
        `vs. GTFS schedule: ${schedW}m (every ${schedHw ?? '—'}m)<br/>` +
        `<span style="color:#94a3b8">Assumes arriving without live tracking; check "Timed exit" if you time leaving home.</span>`,
      waitTipSched: (stop, win, w, hw) =>
        `<strong>Stop Wait Breakdown (${stop})</strong><br/>` +
        `Window: <span class="ltr">${win}</span><br/>` +
        `Based on GTFS scheduled headway ÷ 2: <b>${w} min</b> (every ${hw ?? '—'}m)<br/>` +
        `<span style="color:#94a3b8">Check "Timed exit" if you time leaving home with a live tracker.</span>`,
      waitTipTimed: (stop, realW, gapMed) =>
        `<strong>Timed Exit Active (2.0 min wait)</strong><br/>` +
        `Stop: ${stop}<br/>` +
        `Assumes live tracking before leaving home (saves ~${Math.max(0, realW - 2).toFixed(1)}m vs. ${realW}m random-arrival median${gapMed ? `, every ${gapMed}m` : ''}).`,
      transferStep: (hub, w, risk) => `Transfer @ ${hub}: ${w}m actual${risk !== null ? ` (${risk}% long-wait risk)` : ''}`,
      lblDowFilter: 'Filter all results & calculations by day:',
      dowTipHint: 'Click to toggle • Double-click to solo',
      dowUnfetchedTip: 'Not in fetched data — select this day above and click Analyze',
      dowFilteredSummary: (n, tot, daysStr) => `${n}/${tot}d (${daysStr})`,
      dowShort: { ALL: 'All', Sun: 'Sun', Mon: 'Mon', Tue: 'Tue', Wed: 'Wed', Thu: 'Thu', Fri: 'Fri' },
      dowFull: { Sun: 'Sunday', Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday' },
      minUnit: 'min',
      minShort: 'm',
      kpiD2dAvg: 'Door-to-Door Mean',
      kpiAvg: 'Average Travel Time',
      kpiMed: 'Median (Typical)',
      kpiIqr: (a, b) => `Middle 50%: ${a}–${b} min`,
      kpiP90: '90th Percentile (Safe Budget)',
      kpiP90Sub: '9 in 10 days arrive within this time',
      kpiGrade: 'Reliability Grade',
      kpiGradeSub: (e, p, s) => `Exec ${e} • Stability ${p} • Sched ${s}`,
      kpiGhost: 'Ghost Bus Rate',
      kpiGhostSub: (exec, plan, delay) => `${exec}/${plan} ran${delay !== null ? ` • terminus ${delay >= 0 ? '+' : ''}${delay}m` : ''}`,
      kpiTransfer: 'Actual Transfer Wait',
      kpiTransferSub: (p90, risk) => `P90: ${p90}m${risk !== null ? ` • long-wait risk: ${risk}%` : ''}`,
      kpiOverrun: s => `vs. Scheduled (${s}m)`,
      kpiOverrunSub: p => `${p >= 0 ? '+' : ''}${p}% vs. official timetable`,
      optTitle: 'Departure Time Optimizer — When Should You Leave?',
      optSavings: (win, save, avg, p90) => `Leaving in <strong>${win}</strong> saves <strong>${save} min</strong> on average (Mean ${avg}m, P90 ${p90}m).`,
      optAlreadyBest: avg => `Your chosen window is already among the fastest nearby (Mean ${avg}m).`,
      hourlyTitleAddr: 'Door-to-Door Hourly Profile — Comparing All Options (06:00–21:00)',
      hourlyTitleStop: 'Full-Day Hourly Profile (06:00–21:00) vs. Official Schedule',
      hourlyNote: 'Hover points for detailed stats • Respects Day-of-Week filter',
      gtfsLine: s => `Scheduled (${s}m)`,
      segTitle: 'Sub-Segment & Bottleneck Breakdown',
      segNote: 'Selected Window vs. Off-Peak (11:00–14:00)',
      segRowSel: 'Selected',
      segRowOff: 'Off-Peak',
      segInsightPeak: (seg, cur, off, diff) => `<strong>Main Bottleneck:</strong> <b>${seg}</b> takes <b>${cur} min</b> vs. ${off} min off-peak (<strong>+${diff} min</strong>).`,
      segInsightSmooth: '<strong>Smooth Flow:</strong> Segment speeds match or beat midday off-peak.',
      segInsightRail: '<strong>Dedicated Track:</strong> Light Rail / Train is insulated from road traffic congestion all day.',
      mapTitle: 'Multimodal Route & Congestion Map',
      mapNote: 'Dashed = Walk • Green/Amber/Red = Bus Traffic • Purple = Rail/LRT',
      halfTitle: '30-Minute Bins Around Selected Window',
      halfNote: 'Bar = Mean • Whisker = P90',
      histTitle: 'Duration Distribution (Filtered Window)',
      histNote: '2-minute buckets',
      dowTitle: 'Day-of-Week Comparison',
      dowNote: 'Bar = Mean • Dot = Median • Whisker = P90 • Click bar to filter',
      schedTitle: 'Scheduled vs. Actual GPS Departures (First Leg)',
      schedLegend: 'Planned → Actual GPS median (hover any slot for recent days)',
      schedWinLbl: 'Departures in Selected Window:',
      schedAllLbl: 'All Weekday Departures:',
      schedAllLblFri: 'All Friday Departures:',
      schedTip: (plan, medAct, delay, p90Act, n, recent) =>
        `<strong>Planned Departure: ${plan}</strong><br/>` +
        `Actual GPS Median: <b>${medAct}</b> (${delay >= 0 ? '+' : ''}${delay}m)<br/>` +
        `Actual P90: <b>${p90Act}</b> • Observed on ${n} days<br/>` +
        `<div style="margin-top:5px;border-top:1px solid #334155;padding-top:4px;font-size:11.5px;color:#cbd5e1">` +
        `Recent GPS arrivals:<br/>${recent.join('<br/>')}</div>`,
      tableTitle: n => `Measured Trips Explorer (${n} trips)`,
      tableNote: 'Click column header to sort • Click any row for full trip details',
      thDate: 'Date', thDay: 'Day', thOrigin: 'Depart', thDest: 'Arrive', thDur: 'Total', thVs: 'vs. Sched', thSegs: 'Breakdown (min)',
      modalTitle: (label, date) => `Trip Details — ${label} (${date})`,
      modalSub: (dow, dep, arr) => `${dow} • Ride ${dep} → ${arr}`,
      mKpiTotal: 'Total Duration',
      mKpiFasterThan: p => `Faster than ${p}% of window trips`,
      mKpiVsMed: 'vs. Window Median',
      mKpiMedSub: m => `Window median: ${m} min`,
      mKpiVsSched: 'vs. Official Schedule',
      mKpiSchedSub: s => `Scheduled: ${s} min`,
      mKpiBreak: 'Trip Composition',
      mBreakDirect: (r, w, wt) => `Ride ${r}m • Walk ${w}m • Wait ${wt}m`,
      mBreakTrans: (r, tw, w) => `Ride ${r}m • Transfer ${tw}m • Walk ${w}m`,
      mBreakStop: (r, s) => `Ride ${r}m • Sched ${s}m`,
      mTimelineTitle: 'Door-to-Door Chronological Timeline',
      mLeaveOrig: 'Leave Origin',
      mWalkToStop: (d, stop) => `Walk ${d}m to ${stop}`,
      mWaitStop: 'Wait at Stop',
      mWaitTimedSub: 'Timed exit with live tracker (2.0 min)',
      mWaitGpsSub: gap => `Actual GPS median wait (every ${gap}m)`,
      mWaitSchedSub: hw => `GTFS scheduled headway estimate${hw ? ` (every ${hw}m)` : ''}`,
      mBoardAt: (stop, code) => `Board at ${stop} (#${code})`,
      mAlightAt: (stop, code) => `Alight at ${stop} (#${code})`,
      mTransferAt: hub => `Transfer at ${hub}`,
      mTransferSub: (arr, dep, wm) => `Arrive ${arr} → Board ${dep}${wm > 20 ? ` • Walk ${wm}m` : ''}`,
      mWalkToDest: (d, dest) => `Walk ${d}m to ${dest}`,
      mArriveDest: 'Arrive at Destination',
      mSegCmpTitle: 'Sub-Segment Comparison — This Trip vs. Window Average',
      mSegAvgLbl: a => `avg ${a}m`,
      mStopsTitle: (line, agency) => `Stop-by-Stop GPS Progression — Line ${line} (${agency})`,
      mVehicleBadge: v => `Vehicle #${v}`,
      mStopsLoading: 'Loading stop-by-stop GPS telemetry from local cache...',
      mStopsRailNote: 'Light Rail / Israel Railways runs on dedicated track (GTFS schedule, no road GPS pings).',
      mStopsUnavailable: 'Stop-by-stop GPS data is unavailable for this ride.',
      mThSeq: '#', mThStop: 'Stop', mThActTime: 'Actual GPS', mThElapsed: 'Elapsed', mThStep: 'Step', mThSched: 'Sched', mThDelay: 'Delay',
      mGpsAcc: m => `±${m}m`,
      meanLbl: 'Mean', medLbl: 'Median', p90Lbl: 'P90', tripsLbl: 'Trips',
      noData: 'Not enough data in selected window',
      noItins: 'No transit routes found within walking limit — try increasing up to 800m.',
      unconfirmedHint: 'Pick from list or click Analyze to auto-resolve...',
      placeNotFound: q => `Could not find address or stop for "${q}" — try adding street and city.`,
      savePrompt: 'Name for this saved commute:',
      footSource: 'Source: Israel MOT SIRI GPS & GTFS (OpenBus Stride), Google Routes, GovMap & OpenStreetMap',
      footHint: 'Door2Door / דלת לדלת — Full Empirical Multimodal Diagnostics with Local SQLite Cache',
      lineWord: 'Line',
      skippedHol: n => `excluded ${n} holiday(s)`,
      trLeg1: 'Leg 1 Ride', trWait: 'Transfer Wait', trLeg2: 'Leg 2 Ride',
      carTitle: 'Private Car Benchmark',
      carSourceGoogle: 'Google Routes (Waze + Traffic)',
      carSourceTag: 'Historical Traffic (TomTom)',
      carSourceFallback: 'TomTom (Fallback)',
      carDowBaseline: 'Weekday baseline',
      carDowExact: days => `${days} traffic`,
      carLoadDowOne: day => `🔄 Load ${day} traffic`,
      carLoadDowMulti: '🔄 Load traffic for selected days',
      carLoadingDow: 'Loading day traffic...',
      carFreeFlow: (f, d) => `Free-flow: ${f}m (${d > 0.4 ? `+${d}m traffic` : 'no traffic'})`,
      carRangeSub: (typ, pess) => `Typical ${typ}m • Heavy rush ${pess}m`,
      carDist: km => `${km} km drive`,
      carParkLbl: 'Parking:',
      carVerdictTransitWins: (m, hasWorst) => hasWorst ? `🚌 Transit beats Car worst-case by ${m}m!` : `🚌 Transit beats Car by ${m}m!`,
      carVerdictCarWins: (m, hasWorst) => hasWorst ? `🚗 Car is ${m}m faster (even at worst-case)` : `🚗 Car is ${m}m faster`,
      carVerdictTie: hasWorst => hasWorst ? '⚖️ Matches Car worst-case (±2m)' : '⚖️ About the same as Car (±2m)',
      carVerdictP90: (p90, txt) => `vs. P90 (${p90}m): ${txt}`,
      carVerdictTip: (trAvg, trP90, carTyp, carWorst) =>
        `Transit mean ${trAvg}m (P90: ${trP90}m) vs. Car typical ${carTyp}m${carWorst ? `, worst-case ${carWorst}m` : ''}`,
      carChartLbl: p => `🚗 Car (Historical${p > 0 ? ` +${p}m park` : ''})`,
      carChartLblRange: p => `🚗 Car (Google Typical–Heavy Rush${p > 0 ? ` +${p}m park` : ''})`,
      carTip: (h, tot, pess, free, del, km, park, prov) =>
        `<strong>🚗 Private Car (${String(h).padStart(2, '0')}:00)</strong><br/>` +
        (pess ? `Expected range: <b>${tot}–${pess} min</b>${park > 0 ? ` (incl. ${park}m parking)` : ''}<br/>` : `Historical drive time: <b>${tot} min</b>${park > 0 ? ` (incl. ${park}m parking)` : ''}<br/>`) +
        `Free-flow: ${free} min • Typical traffic delay: <b>+${del} min</b><br/>` +
        `Drive distance: ${km} km (${prov === 'google_routes' ? 'Google Routes' : 'TomTom'})`,
      btnCarMapShow: '🚗 Show Car Route',
      btnCarMapHide: '🚗 Hide Car Route',
      carMapTip: (m, km) => `🚗 Driving route (${km} km • ~${m}m in selected window)`,
    },
  };

  const ALL_DOWS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  const WORK_DOWS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu'];
  const JS_DOW_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  const STATE = {
    lang: 'he',
    mode: 'address', // 'address' | 'stop'
    originPlace: null,
    destPlace: null,
    originStop: null,
    destStop: null,
    dirty: { origin: false, dest: false },
    maxWalkM: 1000,
    cartoKey: '',
    radiusM: 0,
    numDays: 15,
    startMin: 7 * 60 + 30,
    endMin: 8 * 60 + 45,
    discoveredLines: [],
    selectedRouteIds: new Set(),
    fetchDows: new Set(WORK_DOWS),
    dows: new Set(WORK_DOWS),
    activeJobId: null,
    bundle: null,
    activeIdx: 0,
    activeId: null,
    sortKey: 'd',
    sortAsc: false,
    commutes: [],
    map: null,
    mapLayer: null,
    pickerMap: null,
    pickerLayer: null,
    pinTarget: 'origin',
    carParkingMin: 0,
    showCarOnMap: false,
    carDowLoading: false,
  };

  // Offline HTML report: the exporter inlines this SPA and embeds the full result payload here.
  const SNAP = (typeof window !== 'undefined' && window.__D2D_SNAPSHOT__) || null;

  const T = () => I18N[STATE.lang];
  const $ = id => document.getElementById(id);

  const mean = arr => (arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0);
  const pct = (arr, p) => {
    if (!arr.length) return 0;
    const s = [...arr].sort((a, b) => a - b);
    const k = ((s.length - 1) * p) / 100;
    const f = Math.floor(k), c = Math.ceil(k);
    return f === c ? s[f] : s[f] * (c - k) + s[c] * (k - f);
  };
  const std = arr => {
    if (arr.length < 2) return 0;
    const m = mean(arr);
    return Math.sqrt(arr.reduce((s, v) => s + (v - m) ** 2, 0) / (arr.length - 1));
  };
  const fmtMin = m => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const dirArrow = () => (STATE.lang === 'he' ? '←' : '→');
  const cartoTileUrl = () =>
    `https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png${STATE.cartoKey ? '?key=' + encodeURIComponent(STATE.cartoKey) : ''}`;
  const syncWalkSliderUI = () => {
    const sl = $('maxWalkSlider');
    if (sl) sl.value = STATE.maxWalkM;
    const mins = Math.max(1, Math.round(STATE.maxWalkM / 78));
    const el = $('maxWalkVal');
    if (el) el.textContent = `${STATE.maxWalkM.toLocaleString()}m (~${mins}${T().minShort})`;
  };
  const modeIcon = m => (m === 'light_rail' ? '🚊' : m === 'rail' ? '🚆' : m === 'cable_rail' ? '🚡' : '🚌');
  const stopLabel = s => {
    if (!s) return '';
    return STATE.lang === 'en' && s.stop_name_en ? s.stop_name_en : (s.stop_name || s.label || '');
  };

  const tip = $('tooltip');
  function showTip(e, html) {
    tip.innerHTML = html;
    tip.style.direction = STATE.lang === 'he' ? 'rtl' : 'ltr';
    tip.style.textAlign = STATE.lang === 'he' ? 'right' : 'left';
    tip.style.display = 'block';
    tip.style.left = Math.min(window.innerWidth - 290, Math.max(10, e.clientX + 14)) + 'px';
    tip.style.top = Math.min(window.innerHeight - 170, Math.max(10, e.clientY + 14)) + 'px';
  }
  const hideTip = () => { tip.style.display = 'none'; };

  // Decode a compact pre-computed stop progression from the offline snapshot (see ride_stops.build_ride_stops_snapshot)
  function snapshotRideStops(url) {
    const m = /^\/api\/rides\/(\d+)\/stops\?(.*)$/.exec(url);
    if (!m) return null;
    const q = new URLSearchParams(m[2]);
    const pkey = `${q.get('line_ref')}|${q.get('board_seq')}|${q.get('alight_seq')}`;
    const rs = SNAP.ride_stops || {};
    const pattern = (rs.patterns || {})[pkey];
    const ride = (rs.rides || {})[`${m[1]}|${pkey}`];
    if (!pattern || !ride) return null;
    const [vehicleRef, rideDate, cross] = ride;
    return {
      siri_ride_id: parseInt(m[1], 10),
      line_ref: parseInt(q.get('line_ref'), 10),
      date: rideDate,
      vehicle_ref: vehicleRef,
      stops: pattern.map(([seq, code, name, nameEn, city, schedEl], i) => {
        const c = cross[i] || null;
        const elapsed = c ? c[1] : null;
        return {
          seq, stop_code: code, stop_name: name, stop_name_en: nameEn, city,
          actual_time: c ? c[0] : null,
          elapsed_min: elapsed,
          step_min: c ? c[2] : null,
          sched_elapsed_min: schedEl,
          delay_vs_sched_min: elapsed != null ? Math.round((elapsed - schedEl) * 10) / 10 : null,
          gps_dist_m: c ? c[3] : null,
        };
      }),
    };
  }

  async function apiJson(url, opts) {
    if (SNAP) {
      const data = snapshotRideStops(url);
      if (data) return data;
      throw new Error('Not available in offline report');
    }
    const resp = await fetch(url, opts);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}: ${await resp.text()}`);
    return resp.json();
  }

  function populateTimeSelects() {
    const sSel = $('startSel'), eSel = $('endSel');
    sSel.innerHTML = ''; eSel.innerHTML = '';
    sSel.add(new Option('00:00', 0));
    for (let m = 5 * 60; m <= 23 * 60; m += 15) {
      sSel.add(new Option(fmtMin(m), m));
      eSel.add(new Option(fmtMin(m), m));
    }
    eSel.add(new Option('23:59', 23 * 60 + 59));
    syncTimeSelects();
  }
  function syncTimeSelects() {
    $('startSel').value = STATE.startMin;
    $('endSel').value = STATE.endMin;
  }

  function syncModeUI() {
    const isAddr = STATE.mode === 'address';
    $('tabAddress').classList.toggle('active', isAddr);
    $('tabStop').classList.toggle('active', !isAddr);
    $('addrWalkGroup').classList.toggle('hidden', !isAddr);
    $('stopRadiusGroup').classList.toggle('hidden', isAddr);
    $('btnToggleMapPicker').classList.toggle('hidden', !isAddr);
    if (!isAddr) $('pickerMapBox').style.display = 'none';
    $('discoveredBox').style.display = !isAddr && STATE.originStop && STATE.destStop ? 'block' : 'none';

    // Sync input values from mode-specific state
    if (isAddr) {
      setPlaceUI('origin', STATE.originPlace);
      setPlaceUI('dest', STATE.destPlace);
    } else {
      setStopUI('origin', STATE.originStop);
      setStopUI('dest', STATE.destStop);
    }
    applyStaticStrings();
  }

  function applyStaticStrings() {
    const t = T();
    const isAddr = STATE.mode === 'address';
    document.documentElement.lang = STATE.lang;
    document.documentElement.dir = STATE.lang === 'he' ? 'rtl' : 'ltr';
    document.title = t.docTitle;

    $('uiTitle').innerHTML = t.titleHtml;
    $('uiSubtitle').textContent = t.subtitle;
    $('langToggle').textContent = t.langBtn;
    const portalLink = $('btnAppsPortal');
    if (portalLink) {
      portalLink.textContent = t.appsPortal;
      portalLink.href = `${location.protocol}//${location.hostname}:8443/`;
    }
    const isLight = document.documentElement.getAttribute('data-theme') === 'light';
    $('themeToggle').textContent = isLight ? t.themeToDark : t.themeToLight;
    $('btnRefreshGtfs').textContent = t.refreshGtfs;

    $('tabAddress').textContent = t.tabAddress;
    $('tabStop').textContent = t.tabStop;
    $('btnToggleMapPicker').textContent = t.btnMapPicker;
    $('pickerMapHint').textContent = t.pickerHint;
    $('pinModeOrig').textContent = t.pinOrig;
    $('pinModeDest').textContent = t.pinDest;

    $('lblOrigin').textContent = isAddr ? t.lblOriginAddr : t.lblOriginStop;
    $('lblDest').textContent = isAddr ? t.lblDestAddr : t.lblDestStop;
    $('originInput').placeholder = isAddr ? t.phOriginAddr : t.phOriginStop;
    $('destInput').placeholder = isAddr ? t.phDestAddr : t.phDestStop;
    $('discoveredHint').textContent = t.discoveredHint;
    $('lblMaxWalk').textContent = t.lblMaxWalk;
    $('lblAllowTransfers').textContent = t.lblAllowTransfers;
    $('lblTimedExit').textContent = t.lblTimedExit;
    $('lblRadius').textContent = t.lblRadius;
    $('rad0').textContent = t.rad0;
    $('lblLookback').textContent = t.lblLookback;
    if ($('lblFetchDows')) $('lblFetchDows').textContent = t.lblFetchDows;
    if ($('fdowWORK')) $('fdowWORK').textContent = t.fdowWork;
    ALL_DOWS.forEach(k => {
      if ($('fdow' + k)) $('fdow' + k).textContent = t.dowShort[k];
    });
    $('lblExcludeHol').textContent = t.lblExcludeHol;
    if ($('lblIncFri')) $('lblIncFri').textContent = t.lblIncFri;
    $('lblWindow').textContent = t.lblWindow;
    $('preMorn').textContent = t.preMorn;
    $('preAft').textContent = t.preAft;
    $('preEarly').textContent = t.preEarly;
    $('preLate').textContent = t.preLate;
    $('preAll').textContent = t.preAll;
    $('lblTo').textContent = t.lblTo;
    $('btnAnalyze').textContent = isAddr ? t.btnAnalyzeAddr : t.btnAnalyzeStop;
    $('btnSaveCommute').textContent = t.btnSave;
    $('btnExportHtml').textContent = t.btnExport;
    $('ctaHint').textContent = isAddr ? t.ctaHintAddr : t.ctaHintStop;

    $('leaderNote').textContent = t.leaderNote;
    $('lblDowFilter').textContent = t.lblDowFilter;
    if ($('dowTipHint')) $('dowTipHint').textContent = t.dowTipHint;
    ['ALL', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'].forEach(k => {
      $('dow' + k).textContent = t.dowShort[k];
    });
    syncFetchDowPills();
    syncDowPills();
    $('hourlyNote').textContent = t.hourlyNote;
    $('segTitle').textContent = t.segTitle;
    $('segNote').textContent = t.segNote;
    $('mapTitle').textContent = t.mapTitle;
    $('mapNote').textContent = t.mapNote;
    $('halfTitle').textContent = t.halfTitle;
    $('halfNote').textContent = t.halfNote;
    $('histTitle').textContent = t.histTitle;
    $('histNote').textContent = t.histNote;
    $('dowTitle').textContent = t.dowTitle;
    $('dowNote').textContent = t.dowNote;
    $('schedTitle').textContent = t.schedTitle;
    $('schedLegend').textContent = t.schedLegend;
    $('schedWinLbl').textContent = t.schedWinLbl;
    $('schedAllLbl').textContent = t.schedAllLbl;
    syncWalkSliderUI();
    $('tableNote').textContent = t.tableNote;
    $('thDate').textContent = t.thDate;
    $('thDay').textContent = t.thDay;
    $('thOrigin').textContent = t.thOrigin;
    $('thDest').textContent = t.thDest;
    $('thDur').textContent = t.thDur;
    $('thVs').textContent = t.thVs;
    $('thSegs').textContent = t.thSegs;
    $('footSource').textContent = t.footSource;
    $('footHint').textContent = t.footHint;

    if (SNAP) {
      $('snapFiltersTitle').textContent = t.snapFiltersTitle;
      $('snapFiltersHint').textContent = t.snapFiltersHint;
    }

    renderBookmarks();
    renderRecentSearches();
    renderDiscoveredLines();
    if (STATE.bundle) renderResults();
  }

  // Shared Cross-App Cookie + LocalStorage Persistence (Theme, Language, Preferences & Recent Searches)
  const LS_THEME = 'd2d_theme';
  const LS_PREFS = 'd2d_prefs_v1';
  const LS_RECENT = 'd2d_recent_searches_v1';

  function getSharedCookie(name) {
    const m = document.cookie.match(new RegExp('(?:^|;\\s*)' + name + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : null;
  }

  function setSharedCookie(name, val) {
    const sec = location.protocol === 'https:' ? '; Secure' : '';
    document.cookie = `${name}=${encodeURIComponent(val)}; path=/; max-age=31536000; SameSite=Lax${sec}`;
  }

  function savePrefs() {
    if (SNAP) return; // never overwrite live-app preferences from an opened report
    try {
      const theme = document.documentElement.getAttribute('data-theme') || 'dark';
      localStorage.setItem(LS_THEME, theme);
      localStorage.setItem('nanoclaw_theme', theme);
      localStorage.setItem('nanoclaw_lang', STATE.lang);
      setSharedCookie('nanoclaw_theme', theme);
      setSharedCookie('nanoclaw_lang', STATE.lang);
      const data = {
        theme,
        lang: STATE.lang,
        mode: STATE.mode,
        maxWalkM: STATE.maxWalkM,
        radiusM: STATE.radiusM,
        numDays: STATE.numDays,
        startMin: STATE.startMin,
        endMin: STATE.endMin,
        carParkingMin: STATE.carParkingMin,
        showCarOnMap: STATE.showCarOnMap,
        allowTransfers: $('chkTransfers') ? $('chkTransfers').checked : true,
        timedExit: $('chkTimedExit') ? $('chkTimedExit').checked : false,
        includeFriday: STATE.fetchDows.has('Fri'),
        fetchDows: ALL_DOWS.filter(d => STATE.fetchDows.has(d)),
        excludeHolidays: $('chkHolidays') ? $('chkHolidays').checked : true,
        originPlace: STATE.originPlace,
        destPlace: STATE.destPlace,
        originStop: STATE.originStop,
        destStop: STATE.destStop,
      };
      localStorage.setItem(LS_PREFS, JSON.stringify(data));
    } catch {}
  }

  function loadPrefs() {
    try {
      const sharedTheme = getSharedCookie('nanoclaw_theme') || localStorage.getItem('nanoclaw_theme');
      const sharedLang = getSharedCookie('nanoclaw_lang') || localStorage.getItem('nanoclaw_lang');
      const theme = (sharedTheme === 'light' || sharedTheme === 'dark') ? sharedTheme : localStorage.getItem(LS_THEME);
      if (theme === 'light' || theme === 'dark') {
        document.documentElement.setAttribute('data-theme', theme);
      }
      if (sharedLang === 'he' || sharedLang === 'en') {
        STATE.lang = sharedLang;
      }
      const raw = localStorage.getItem(LS_PREFS);
      if (!raw) return false;
      const p = JSON.parse(raw);
      if (!sharedTheme && (p.theme === 'light' || p.theme === 'dark')) {
        document.documentElement.setAttribute('data-theme', p.theme);
      }
      if (!sharedLang && (p.lang === 'he' || p.lang === 'en')) {
        STATE.lang = p.lang;
      }
      if (p.mode === 'address' || p.mode === 'stop') STATE.mode = p.mode;
      if (typeof p.maxWalkM === 'number') STATE.maxWalkM = Math.max(200, Math.min(2000, p.maxWalkM));
      if (typeof p.radiusM === 'number') STATE.radiusM = p.radiusM;
      if (typeof p.numDays === 'number') STATE.numDays = p.numDays;
      if (typeof p.startMin === 'number' && typeof p.endMin === 'number' && p.startMin < p.endMin) {
        STATE.startMin = p.startMin;
        STATE.endMin = p.endMin;
      }
      if (typeof p.carParkingMin === 'number') STATE.carParkingMin = p.carParkingMin;
      if (typeof p.showCarOnMap === 'boolean') STATE.showCarOnMap = p.showCarOnMap;
      if ($('chkTransfers') && typeof p.allowTransfers === 'boolean') $('chkTransfers').checked = p.allowTransfers;
      if ($('chkTimedExit') && typeof p.timedExit === 'boolean') $('chkTimedExit').checked = p.timedExit;
      if (Array.isArray(p.fetchDows)) {
        const clean = p.fetchDows.filter(d => ALL_DOWS.includes(d));
        if (clean.length) STATE.fetchDows = new Set(clean);
      } else if (typeof p.includeFriday === 'boolean') {
        STATE.fetchDows = new Set(p.includeFriday ? ALL_DOWS : WORK_DOWS);
      }
      if ($('chkHolidays') && typeof p.excludeHolidays === 'boolean') $('chkHolidays').checked = p.excludeHolidays;
      if (p.originPlace && p.originPlace.lat) STATE.originPlace = p.originPlace;
      if (p.destPlace && p.destPlace.lat) STATE.destPlace = p.destPlace;
      if (p.originStop && p.originStop.stop_code) STATE.originStop = p.originStop;
      if (p.destStop && p.destStop.stop_code) STATE.destStop = p.destStop;
      return true;
    } catch {
      return false;
    }
  }

  function loadRecentSearches() {
    try {
      const raw = localStorage.getItem(LS_RECENT);
      const arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr : [];
    } catch {
      return [];
    }
  }

  function saveRecentSearches(list) {
    try { localStorage.setItem(LS_RECENT, JSON.stringify(list.slice(0, 8))); } catch {}
  }

  function recordRecentSearch() {
    const isAddr = STATE.mode === 'address';
    if (isAddr && (!STATE.originPlace || !STATE.destPlace)) return;
    if (!isAddr && (!STATE.originStop || !STATE.destStop)) return;
    const entry = isAddr
      ? {
          key: `addr:${STATE.originPlace.lat.toFixed(4)},${STATE.originPlace.lon.toFixed(4)}->${STATE.destPlace.lat.toFixed(4)},${STATE.destPlace.lon.toFixed(4)}`,
          mode: 'address',
          originPlace: STATE.originPlace,
          destPlace: STATE.destPlace,
          maxWalkM: STATE.maxWalkM,
          startMin: STATE.startMin,
          endMin: STATE.endMin,
          fetchDows: ALL_DOWS.filter(d => STATE.fetchDows.has(d)),
          ts: Date.now(),
        }
      : {
          key: `stop:${STATE.originStop.stop_code}->${STATE.destStop.stop_code}`,
          mode: 'stop',
          originStop: STATE.originStop,
          destStop: STATE.destStop,
          radiusM: STATE.radiusM,
          startMin: STATE.startMin,
          endMin: STATE.endMin,
          fetchDows: ALL_DOWS.filter(d => STATE.fetchDows.has(d)),
          ts: Date.now(),
        };
    const prev = loadRecentSearches().filter(x => x.key !== entry.key);
    prev.unshift(entry);
    saveRecentSearches(prev);
    renderRecentSearches();
  }

  function renderRecentSearches() {
    const bar = $('recentBar');
    if (!bar) return;
    const list = loadRecentSearches();
    if (!list.length) {
      bar.classList.add('hidden');
      bar.innerHTML = '';
      return;
    }
    const t = T();
    const arr = dirArrow();
    bar.innerHTML = `<span class="bookmarks-label">${t.recentLabel}</span>` + list.map((r, idx) => {
      const origLbl = r.mode === 'address' ? (r.originPlace ? r.originPlace.label : '') : stopLabel(r.originStop);
      const destLbl = r.mode === 'address' ? (r.destPlace ? r.destPlace.label : '') : stopLabel(r.destStop);
      const short = s => (s && s.length > 22 ? s.slice(0, 21) + '…' : s);
      const win = `${fmtMin(r.startMin)}–${fmtMin(r.endMin)}`;
      return `<span class="recent-chip" data-ridx="${idx}" title="${origLbl} ${arr} ${destLbl} (${win})">
        <span>${short(origLbl)} ${arr} ${short(destLbl)}</span>
        <span class="recent-time ltr">${win}</span>
        <span class="bm-del" data-rdel="${idx}" title="Remove">&times;</span>
      </span>`;
    }).join('') + `<button class="recent-clear" id="btnClearRecent">${t.recentClear}</button>`;
    bar.classList.remove('hidden');

    bar.querySelectorAll('.recent-chip').forEach(el => {
      el.addEventListener('click', async e => {
        const del = e.target.closest('[data-rdel]');
        if (del) {
          e.stopPropagation();
          const cur = loadRecentSearches();
          cur.splice(parseInt(del.dataset.rdel, 10), 1);
          saveRecentSearches(cur);
          renderRecentSearches();
          return;
        }
        const r = list[parseInt(el.dataset.ridx, 10)];
        if (!r) return;
        STATE.mode = r.mode || 'address';
        if (typeof r.startMin === 'number' && typeof r.endMin === 'number') {
          STATE.startMin = r.startMin;
          STATE.endMin = r.endMin;
          syncTimeSelects();
          syncPresetHighlight(`${fmtMin(r.startMin)}-${fmtMin(r.endMin)}`);
        }
        if (Array.isArray(r.fetchDows)) {
          const clean = r.fetchDows.filter(d => ALL_DOWS.includes(d));
          if (clean.length) {
            STATE.fetchDows = new Set(clean);
            syncFetchDowPills();
          }
        }
        if (STATE.mode === 'address') {
          STATE.originPlace = r.originPlace;
          STATE.destPlace = r.destPlace;
          if (r.maxWalkM) STATE.maxWalkM = Math.max(200, Math.min(2000, r.maxWalkM));
          syncWalkSliderUI();
          syncModeUI();
          updatePickerPins();
          savePrefs();
          startAnalysis();
        } else {
          syncModeUI();
          await selectStopPairByCodes(r.originStop.stop_code, r.destStop.stop_code, r.radiusM || 0);
          savePrefs();
          startAnalysis();
        }
      });
    });

    const clr = $('btnClearRecent');
    if (clr) {
      clr.addEventListener('click', () => {
        saveRecentSearches([]);
        renderRecentSearches();
      });
    }
  }

  async function loadHealth() {
    if (SNAP) return;
    try {
      const h = await apiJson('/api/health');
      if (h.carto_api_key) STATE.cartoKey = h.carto_api_key;
      $('statusDot').classList.toggle('warn', !h.gtfs_indexed);
      $('statusText').textContent = h.gtfs_indexed
        ? T().statusReady(h.stops_count, h.siri_cache.route_days)
        : T().statusNoGtfs;
    } catch {
      $('statusText').textContent = 'Offline';
    }
  }

  // Bookmarks
  async function loadBookmarks() {
    if (SNAP) return;
    try { STATE.commutes = await apiJson('/api/commutes'); } catch { STATE.commutes = []; }
    renderBookmarks();
  }

  function renderBookmarks() {
    const t = T();
    const defaults = [
      {
        mode: 'address', name: t.defAddr1, builtin: true,
        origin_label: 'דיזנגוף 50, תל אביב יפו', origin_lat: 32.0753, origin_lon: 34.7751,
        dest_label: 'חיים לבנון 55, תל אביב יפו', dest_lat: 32.1133, dest_lon: 34.8044,
        radius_m: 1000, preferred_start: '07:30', preferred_end: '08:45',
      },
      {
        mode: 'address', name: t.defAddr2, builtin: true,
        origin_label: 'חיים לבנון 55, תל אביב יפו', origin_lat: 32.1133, origin_lon: 34.8044,
        dest_label: 'דיזנגוף 50, תל אביב יפו', dest_lat: 32.0753, dest_lon: 34.7751,
        radius_m: 1000, preferred_start: '15:30', preferred_end: '17:00',
      },
      {
        mode: 'stop', name: t.defStop1, builtin: true,
        origin_stop_code: 25609, dest_stop_code: 27065,
        radius_m: 0, preferred_start: '07:30', preferred_end: '08:45',
      },
    ];
    const items = [...STATE.commutes, ...defaults];
    const bar = $('bookmarksBar');
    bar.innerHTML = `<span class="bookmarks-label">${t.bookmarksLabel}</span>` + items.map((c, idx) => `
      <span class="bm-chip" data-bm-idx="${idx}">
        <span>${c.name}</span>
        ${c.builtin ? '' : `<span class="bm-del" data-del-id="${c.id}" title="Delete">&times;</span>`}
      </span>
    `).join('');

    bar.querySelectorAll('.bm-chip').forEach(el => {
      el.addEventListener('click', async e => {
        const del = e.target.closest('.bm-del');
        if (del) {
          e.stopPropagation();
          await apiJson(`/api/commutes/${del.dataset.delId}`, { method: 'DELETE' });
          loadBookmarks();
          return;
        }
        const item = items[parseInt(el.dataset.bmIdx)];
        const m = item.mode || 'stop';
        STATE.mode = m;
        if (item.preferred_start && item.preferred_end) {
          const toM = s => parseInt(s.slice(0, 2)) * 60 + parseInt(s.slice(3, 5));
          STATE.startMin = toM(item.preferred_start);
          STATE.endMin = toM(item.preferred_end);
          syncTimeSelects();
          syncPresetHighlight(`${item.preferred_start}-${item.preferred_end}`);
        }
        if (item.preferred_days) {
          const parsed = String(item.preferred_days).split(',').map(s => s.trim()).filter(d => ALL_DOWS.includes(d));
          if (parsed.length) {
            STATE.fetchDows = new Set(parsed);
            syncFetchDowPills();
          }
        }
        if (m === 'address') {
          STATE.originPlace = { kind: 'address', label: item.origin_label, lat: item.origin_lat, lon: item.origin_lon };
          STATE.destPlace = { kind: 'address', label: item.dest_label, lat: item.dest_lat, lon: item.dest_lon };
          STATE.maxWalkM = Math.max(200, Math.min(2000, item.radius_m || 1000));
          syncWalkSliderUI();
          syncModeUI();
          updatePickerPins();
          startAnalysis();
        } else {
          syncModeUI();
          await selectStopPairByCodes(item.origin_stop_code, item.dest_stop_code, item.radius_m || 0);
          startAnalysis();
        }
      });
    });
  }

  function setPlaceUI(which, place) {
    STATE[which + 'Place'] = place;
    STATE.dirty[which] = false;
    const inp = $(which + 'Input'), meta = $(which + 'Meta');
    if (place) {
      inp.value = place.label;
      meta.textContent = `${place.sublabel ? place.sublabel + ' • ' : ''}${place.lat.toFixed(4)}, ${place.lon.toFixed(4)}`;
    } else {
      inp.value = ''; meta.textContent = '';
    }
    $(which + 'Dropdown').style.display = 'none';
  }

  function setStopUI(which, stop) {
    STATE[which + 'Stop'] = stop;
    STATE.dirty[which] = false;
    const inp = $(which + 'Input'), meta = $(which + 'Meta');
    if (stop) {
      inp.value = `${stopLabel(stop)} (${stop.stop_code})`;
      meta.textContent = `${stop.city || ''} • #${stop.stop_code}`;
    } else {
      inp.value = ''; meta.textContent = '';
    }
    $(which + 'Dropdown').style.display = 'none';
  }

  async function selectStopPairByCodes(origCode, destCode, radiusM = 0) {
    try {
      const [o, d] = await Promise.all([apiJson(`/api/stops/${origCode}`), apiJson(`/api/stops/${destCode}`)]);
      setStopUI('origin', o);
      setStopUI('dest', d);
      STATE.radiusM = radiusM;
      document.querySelectorAll('#radiusPills .pill').forEach(p => p.classList.toggle('active', parseInt(p.dataset.radius) === radiusM));
      await discoverDirectLines();
    } catch (e) { console.error(e); }
  }

  // Unified Autocomplete (works in both Address mode & Stop mode!)
  function setupAutocomplete(which) {
    const inp = $(which + 'Input');
    const dd = $(which + 'Dropdown');
    let timer = null, items = [], activeIdx = -1, reqSeq = 0;

    function pickItem(item) {
      if (STATE.mode === 'address') {
        setPlaceUI(which, {
          kind: item.kind,
          label: STATE.lang === 'en' && item.label_en ? item.label_en : item.label,
          sublabel: item.sublabel || '',
          lat: item.lat,
          lon: item.lon,
          stop_code: item.stop_code,
        });
        updatePickerPins();
      } else {
        setStopUI(which, item);
        discoverDirectLines();
      }
    }

    function renderDd() {
      if (!items.length) { dd.style.display = 'none'; return; }
      const t = T();
      dd.innerHTML = items.map((s, i) => {
        if (STATE.mode === 'address') {
          const isAddr = s.kind === 'address';
          const lbl = STATE.lang === 'en' && s.label_en ? s.label_en : s.label;
          return `
            <div class="ac-item ${i === activeIdx ? 'active' : ''}" data-i="${i}">
              <div>
                <div class="ac-name">${lbl}</div>
                <div class="ac-meta">${s.sublabel || ''}</div>
              </div>
              <span class="ac-kind ${isAddr ? 'addr' : 'stop'}">${isAddr ? t.kindAddr : t.kindStop}</span>
            </div>
          `;
        }
        return `
          <div class="ac-item ${i === activeIdx ? 'active' : ''}" data-i="${i}">
            <div>
              <div class="ac-name">${stopLabel(s)}</div>
              <div class="ac-meta">${s.city || ''}${s.street ? ' • ' + s.street : ''}</div>
            </div>
            <span class="ac-code">${s.stop_code}</span>
          </div>
        `;
      }).join('');
      dd.style.display = 'block';
      dd.querySelectorAll('.ac-item').forEach(el => {
        el.addEventListener('mousedown', e => {
          e.preventDefault();
          pickItem(items[parseInt(el.dataset.i)]);
        });
      });
    }

    inp.addEventListener('input', () => {
      const q = inp.value.trim();
      clearTimeout(timer);
      // Mark field dirty so Analyze never silently reuses stale coordinates from a previous search
      STATE.dirty[which] = true;
      $(which + 'Meta').textContent = q.length >= 2 ? T().unconfirmedHint : '';
      if (q.length < 2) { items = []; dd.style.display = 'none'; return; }
      const mySeq = ++reqSeq;
      timer = setTimeout(async () => {
        try {
          const ep = STATE.mode === 'address' ? '/api/places/search' : '/api/stops/search';
          const res = await apiJson(`${ep}?q=${encodeURIComponent(q)}&limit=12`);
          if (mySeq !== reqSeq) return; // Ignore stale out-of-order response
          items = res;
          activeIdx = items.length ? 0 : -1;
          renderDd();
        } catch {
          if (mySeq === reqSeq) dd.style.display = 'none';
        }
      }, 200);
    });

    inp.addEventListener('keydown', e => {
      if (dd.style.display === 'block') {
        if (e.key === 'ArrowDown') { e.preventDefault(); activeIdx = Math.min(items.length - 1, activeIdx + 1); renderDd(); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); activeIdx = Math.max(0, activeIdx - 1); renderDd(); }
        else if (e.key === 'Enter' && activeIdx >= 0) { e.preventDefault(); pickItem(items[activeIdx]); }
        else if (e.key === 'Escape') { dd.style.display = 'none'; }
      } else if (e.key === 'Enter' && STATE.dirty[which]) {
        e.preventDefault();
        resolveFieldIfDirty(which);
      }
    });
    inp.addEventListener('blur', () => setTimeout(() => { dd.style.display = 'none'; }, 160));
  }

  async function resolveFieldIfDirty(which) {
    const isAddr = STATE.mode === 'address';
    const current = isAddr ? STATE[which + 'Place'] : STATE[which + 'Stop'];
    const rawText = $(which + 'Input').value.trim();
    if (!rawText) return false;
    // Also detect manual edits even if input event didn't fire (e.g., autofill)
    const expectedText = current
      ? (isAddr ? current.label : `${stopLabel(current)} (${current.stop_code})`)
      : '';
    if (!STATE.dirty[which] && current && rawText === expectedText) return true;

    const ep = isAddr ? '/api/places/search' : '/api/stops/search';
    const matches = await apiJson(`${ep}?q=${encodeURIComponent(rawText)}&limit=5`);
    if (!matches || !matches.length) {
      alert(T().placeNotFound(rawText));
      return false;
    }
    const best = matches[0];
    if (isAddr) {
      setPlaceUI(which, {
        kind: best.kind,
        label: STATE.lang === 'en' && best.label_en ? best.label_en : best.label,
        sublabel: best.sublabel || '',
        lat: best.lat,
        lon: best.lon,
        stop_code: best.stop_code,
      });
      updatePickerPins();
    } else {
      setStopUI(which, best);
      await discoverDirectLines();
    }
    return true;
  }

  // Map Pin Picker
  function ensurePickerMap() {
    if (typeof L === 'undefined') return;
    if (!STATE.pickerMap) {
      STATE.pickerMap = L.map('pickerMap', { attributionControl: false }).setView([32.085, 34.81], 12);
      L.tileLayer(cartoTileUrl(), { subdomains: 'abcd', maxZoom: 20 }).addTo(STATE.pickerMap);
      STATE.pickerLayer = L.layerGroup().addTo(STATE.pickerMap);
      STATE.pickerMap.on('click', async e => {
        const { lat, lng } = e.latlng;
        const target = STATE.pinTarget;
        const rev = await apiJson(`/api/places/reverse?lat=${lat.toFixed(6)}&lon=${lng.toFixed(6)}`);
        setPlaceUI(target, rev);
        // Auto-advance pin target from origin -> dest
        STATE.pinTarget = target === 'origin' ? 'dest' : 'origin';
        $('pinModeOrig').classList.toggle('active', STATE.pinTarget === 'origin');
        $('pinModeDest').classList.toggle('active', STATE.pinTarget === 'dest');
        updatePickerPins();
      });
    }
    updatePickerPins();
    setTimeout(() => STATE.pickerMap.invalidateSize(), 120);
  }

  function updatePickerPins() {
    if (!STATE.pickerMap || !STATE.pickerLayer) return;
    STATE.pickerLayer.clearLayers();
    const pts = [];
    if (STATE.originPlace) {
      pts.push([STATE.originPlace.lat, STATE.originPlace.lon]);
      L.marker([STATE.originPlace.lat, STATE.originPlace.lon], { icon: makePinIcon('map-pin-orig', 'A') })
        .bindTooltip(STATE.originPlace.label).addTo(STATE.pickerLayer);
    }
    if (STATE.destPlace) {
      pts.push([STATE.destPlace.lat, STATE.destPlace.lon]);
      L.marker([STATE.destPlace.lat, STATE.destPlace.lon], { icon: makePinIcon('map-pin-dest', 'B') })
        .bindTooltip(STATE.destPlace.label).addTo(STATE.pickerLayer);
    }
    const fit = () => {
      if (!STATE.pickerMap) return;
      STATE.pickerMap.invalidateSize(false);
      if (pts.length === 2) STATE.pickerMap.fitBounds(L.latLngBounds(pts), { padding: [30, 30], maxZoom: 15, animate: false });
      else if (pts.length === 1) STATE.pickerMap.setView(pts[0], 14);
    };
    fit();
    setTimeout(fit, 140);
  }

  // Stop-mode direct line discovery
  async function discoverDirectLines() {
    if (SNAP) return;
    if (!STATE.originStop || !STATE.destStop) return;
    try {
      const res = await apiJson(`/api/routes/discover?origin=${STATE.originStop.stop_code}&dest=${STATE.destStop.stop_code}&radius_m=${STATE.radiusM}`);
      STATE.discoveredLines = res.lines || [];
      STATE.selectedRouteIds = new Set();
      const seen = new Set();
      for (const ln of STATE.discoveredLines) {
        const key = `${ln.operator_ref}:${ln.route_short_name}`;
        if (!seen.has(key)) { seen.add(key); STATE.selectedRouteIds.add(ln.route_id); }
        if (STATE.selectedRouteIds.size >= 4) break;
      }
      if (STATE.mode === 'stop') $('discoveredBox').style.display = 'block';
      renderDiscoveredLines();
    } catch { $('discoveredBox').style.display = 'none'; }
  }

  function renderDiscoveredLines() {
    if (STATE.mode !== 'stop' || !STATE.originStop || !STATE.destStop) return;
    const t = T(), list = STATE.discoveredLines;
    $('discoveredTitle').textContent = list.length ? t.discoveredTitle(list.length) : t.discoveredNone;
    $('discoveredLines').innerHTML = list.slice(0, 14).map(ln => {
      const sel = STATE.selectedRouteIds.has(ln.route_id);
      const walk = ln.total_walk_m > 0 ? ` • ${Math.round(ln.total_walk_m)}m` : '';
      return `
        <button class="line-choice ${sel ? 'selected' : ''}" data-rid="${ln.route_id}">
          <span class="line-num-badge">${ln.route_short_name}</span>
          <span>${ln.agency_name}</span>
          <span style="color:var(--muted);font-size:11.5px">(${ln.scheduled_min}${t.minShort}${walk})</span>
        </button>
      `;
    }).join('');
    $('discoveredLines').querySelectorAll('.line-choice').forEach(btn => {
      btn.addEventListener('click', () => {
        const rid = parseInt(btn.dataset.rid);
        if (STATE.selectedRouteIds.has(rid)) { if (STATE.selectedRouteIds.size > 1) STATE.selectedRouteIds.delete(rid); }
        else if (STATE.selectedRouteIds.size < 5) STATE.selectedRouteIds.add(rid);
        renderDiscoveredLines();
      });
    });
  }

  function setLoadingState(active, origLbl, destLbl) {
    const skel = $('loadingSkeleton');
    if (active) {
      closeTripModal();
      STATE.bundle = null;
      STATE.activeJobId = null;
      $('resultsArea').classList.add('hidden');
      $('btnExportHtml').classList.add('hidden');
      const o = origLbl || $('originInput').value.trim() || '...';
      const d = destLbl || $('destInput').value.trim() || '...';
      $('skelBannerTitle').textContent = T().loadingFor(o, d);
      $('skelBannerSub').textContent = T().loadingSub;
      skel.classList.remove('hidden');
    } else {
      skel.classList.add('hidden');
    }
  }

  // SSE Job Watcher
  function watchJob(jobId, titleText, onDone, onError) {
    const box = $('progressBox');
    box.style.display = 'block';
    $('progressTitle').textContent = titleText;
    $('progressFill').style.width = '4%';
    $('progressPct').textContent = '4%';
    $('progressMsg').textContent = '';

    const es = new EventSource(`/api/jobs/${jobId}/stream`);
    es.onmessage = async ev => {
      const data = JSON.parse(ev.data);
      const p = Math.round((data.progress || 0) * 100);
      $('progressFill').style.width = p + '%';
      $('progressPct').textContent = p + '%';
      $('progressMsg').textContent = data.message || '';
      if (data.status === 'done') {
        es.close();
        const full = await apiJson(`/api/jobs/${jobId}`);
        setTimeout(() => { box.style.display = 'none'; }, 350);
        onDone(full);
      } else if (data.status === 'error') {
        es.close();
        $('progressMsg').textContent = 'Error: ' + (data.error || data.message);
        $('btnAnalyze').disabled = false;
        if (onError) onError(data.error || data.message);
        applyStaticStrings();
      }
    };
    es.onerror = async () => {
      es.close();
      try {
        const full = await apiJson(`/api/jobs/${jobId}`);
        if (full.status === 'done') { box.style.display = 'none'; onDone(full); return; }
        if (full.status === 'error') { if (onError) onError(full.error || full.message); }
      } catch {
        if (onError) onError('Connection lost');
      }
    };
  }

  async function startAnalysis() {
    const btn = $('btnAnalyze');
    btn.disabled = true;
    btn.textContent = T().btnAnalyzing;
    setLoadingState(true);

    try {
      // Auto-resolve edited origin/dest text boxes if user didn't click a dropdown item
      const okOrig = await resolveFieldIfDirty('origin');
      const okDest = okOrig ? await resolveFieldIfDirty('dest') : false;
      const isAddr = STATE.mode === 'address';
      if (!okOrig || !okDest || (isAddr && (!STATE.originPlace || !STATE.destPlace)) || (!isAddr && (!STATE.originStop || !STATE.destStop))) {
        setLoadingState(false);
        btn.disabled = false;
        applyStaticStrings();
        return;
      }

      // Refresh skeleton banner with the exact resolved labels & persist to localStorage
      const origLbl = isAddr ? STATE.originPlace.label : stopLabel(STATE.originStop);
      const destLbl = isAddr ? STATE.destPlace.label : stopLabel(STATE.destStop);
      $('skelBannerTitle').textContent = T().loadingFor(origLbl, destLbl);
      savePrefs();
      recordRecentSearch();

      let endpoint, payload, title;
      const reqDows = ALL_DOWS.filter(d => STATE.fetchDows.has(d));
      const useDows = reqDows.length ? reqDows : [...WORK_DOWS];
      if (isAddr) {
        endpoint = '/api/trip/analyze';
        title = T().progressAddrTitle;
        payload = {
          origin_lat: STATE.originPlace.lat,
          origin_lon: STATE.originPlace.lon,
          origin_label: STATE.originPlace.label,
          dest_lat: STATE.destPlace.lat,
          dest_lon: STATE.destPlace.lon,
          dest_label: STATE.destPlace.label,
          max_walk_m: STATE.maxWalkM,
          allow_transfers: $('chkTransfers').checked,
          num_days: STATE.numDays,
          include_friday: useDows.includes('Fri'),
          days_of_week: useDows,
          exclude_holidays: $('chkHolidays').checked,
          start_min: STATE.startMin,
          end_min: STATE.endMin,
        };
      } else {
        endpoint = '/api/analyze';
        title = T().progressStopTitle;
        payload = {
          origin_stop_code: STATE.originStop.stop_code,
          dest_stop_code: STATE.destStop.stop_code,
          radius_m: STATE.radiusM,
          route_ids: STATE.selectedRouteIds.size ? [...STATE.selectedRouteIds] : null,
          num_days: STATE.numDays,
          include_friday: useDows.includes('Fri'),
          days_of_week: useDows,
          exclude_holidays: $('chkHolidays').checked,
          start_min: STATE.startMin,
          end_min: STATE.endMin,
        };
      }
      const { job_id } = await apiJson(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      STATE.activeJobId = job_id;
      watchJob(
        job_id,
        title,
        full => {
          setLoadingState(false);
          btn.disabled = false;
          STATE.bundle = full.result;
          STATE.activeIdx = 0;
          STATE.activeId = null;
          const avail = getBundleAvailableDows(STATE.bundle);
          STATE.dows = new Set(avail);
          applyStaticStrings();
          $('btnExportHtml').classList.remove('hidden');
          $('resultsArea').classList.remove('hidden');
          renderResults();
          loadHealth();
        },
        () => {
          setLoadingState(false);
          btn.disabled = false;
        },
      );
    } catch (e) {
      setLoadingState(false);
      btn.disabled = false;
      applyStaticStrings();
      alert(e.message);
    }
  }

  function isoDateToDow(isoStr) {
    if (!isoStr || typeof isoStr !== 'string') return null;
    const d = new Date(isoStr + 'T12:00:00Z');
    return Number.isNaN(d.getTime()) ? null : JS_DOW_NAMES[d.getUTCDay()];
  }

  function getBundleAvailableDows(bundle) {
    if (!bundle) return [...WORK_DOWS];
    const found = new Set();
    const explicit = bundle.days_of_week || (bundle.params && bundle.params.days_of_week);
    if (Array.isArray(explicit)) {
      explicit.forEach(d => { if (ALL_DOWS.includes(d)) found.add(d); });
    }
    (bundle.dates || []).forEach(iso => {
      const w = isoDateToDow(iso);
      if (w && ALL_DOWS.includes(w)) found.add(w);
    });
    const list = bundle.mode === 'address' ? (bundle.itineraries || []) : (bundle.analyses || []);
    list.forEach(item => {
      (item.trips || []).forEach(tr => {
        if (ALL_DOWS.includes(tr.w)) found.add(tr.w);
      });
    });
    const ordered = ALL_DOWS.filter(d => found.has(d));
    return ordered.length ? ordered : [...WORK_DOWS];
  }

  function getFilteredDatesCount(bundle, dows) {
    const dates = (bundle && bundle.dates) || [];
    if (!dates.length) return 0;
    let cnt = 0;
    for (const iso of dates) {
      const w = isoDateToDow(iso);
      if (w && dows.has(w)) cnt += 1;
    }
    return cnt;
  }

  function isFridayOnlyFilter(dows) {
    return dows.size === 1 && dows.has('Fri');
  }

  function getActiveBoardTimes(leg, dows) {
    if (isFridayOnlyFilter(dows) && Array.isArray(leg.schedule_board_times_friday) && leg.schedule_board_times_friday.length) {
      return leg.schedule_board_times_friday;
    }
    return leg.schedule_board_times || [];
  }

  // Recompute exact Ghost Bus Rate & Terminus Delay live for the active days of week and time window
  function computeLiveGhostFromRecords(records, startMin, endMin, dows) {
    if (!Array.isArray(records) || !records.length) return null;
    const dayRecs = records.filter(r => dows.has(r[0]));
    if (!dayRecs.length) {
      return { planned: 0, executed: 0, ghost_count: 0, execution_rate_pct: null, ghost_rate_pct: null, avg_terminus_delay_min: null };
    }
    const winRecs = dayRecs.filter(r => r[1] >= startMin && r[1] <= endMin);
    const useRecs = winRecs.length >= 5 ? winRecs : dayRecs;
    const planned = useRecs.length;
    let executed = 0;
    const delays = [];
    for (const r of useRecs) {
      if (r[2]) {
        executed += 1;
        if (r[3] != null) delays.push(r[3]);
      }
    }
    const ghost = planned - executed;
    return {
      planned,
      executed,
      ghost_count: ghost,
      execution_rate_pct: Math.round((1000 * executed) / planned) / 10,
      ghost_rate_pct: Math.round((1000 * ghost) / planned) / 10,
      avg_terminus_delay_min: delays.length ? Math.round(mean(delays) * 10) / 10 : null,
    };
  }

  function computeLiveItineraryGhost(it, startMin, endMin, dows) {
    const legs = it.legs || [];
    if (!legs.length) return it.ghost_summary;
    if (legs.length === 1) {
      const recs = legs[0].ghost_buses && legs[0].ghost_buses.records;
      const live = computeLiveGhostFromRecords(recs, startMin, endMin, dows);
      return live || it.ghost_summary;
    }
    const recs0 = legs[0].ghost_buses && legs[0].ghost_buses.records;
    const recs1 = legs[1].ghost_buses && legs[1].ghost_buses.records;
    const live0 = computeLiveGhostFromRecords(recs0, startMin, endMin, dows);
    const live1 = computeLiveGhostFromRecords(recs1, startMin, Math.min(1439, endMin + 35), dows);
    if (!live0 && !live1) return it.ghost_summary;
    const fb0 = legs[0].ghost_buses && (legs[0].ghost_buses.window.planned >= 5 ? legs[0].ghost_buses.window : legs[0].ghost_buses.overall);
    const fb1 = legs[1].ghost_buses && (legs[1].ghost_buses.window.planned >= 5 ? legs[1].ghost_buses.window : legs[1].ghost_buses.overall);
    const g0 = live0 || fb0 || { planned: 0, executed: 0, ghost_count: 0, execution_rate_pct: null, avg_terminus_delay_min: null };
    const g1 = live1 || fb1 || { planned: 0, executed: 0, ghost_count: 0, execution_rate_pct: null, avg_terminus_delay_min: null };
    const e1 = g0.execution_rate_pct != null ? g0.execution_rate_pct : 96.0;
    const e2 = g1.execution_rate_pct != null ? g1.execution_rate_pct : 96.0;
    const combinedExec = Math.round(((e1 / 100) * (e2 / 100)) * 1000) / 10;
    return {
      planned: (g0.planned || 0) + (g1.planned || 0),
      executed: (g0.executed || 0) + (g1.executed || 0),
      ghost_count: (g0.ghost_count || 0) + (g1.ghost_count || 0),
      execution_rate_pct: combinedExec,
      ghost_rate_pct: Math.round((100 - combinedExec) * 10) / 10,
      avg_terminus_delay_min: g0.avg_terminus_delay_min ?? null,
    };
  }

  function computeLiveTransferStats(baseStats, filteredTrips, leg1) {
    if (!baseStats) return null;
    const waits = filteredTrips.map(x => x.transfer_wait_min).filter(v => typeof v === 'number' && !Number.isNaN(v));
    if (!waits.length) {
      return { ...baseStats, actual_wait_mean_min: null, actual_wait_p90_min: null, missed_connection_risk_pct: null };
    }
    const leg2LiveHw = leg1 ? computeLiveSchedHeadway(getActiveBoardTimes(leg1, STATE.dows), STATE.startMin, Math.min(1439, STATE.endMin + 35)) : null;
    const leg2Hw = (leg2LiveHw && leg2LiveHw.avg_headway_min) || baseStats.leg2_headway_min || 12.0;
    const trWalk = Number(baseStats.transfer_walk_min || 0);
    const longThresh = Math.max(12.0, trWalk + leg2Hw * 0.9);
    const missedPct = Math.round((1000 * waits.filter(w => w >= longThresh).length) / waits.length) / 10;
    return {
      ...baseStats,
      actual_wait_mean_min: Math.round(mean(waits) * 10) / 10,
      actual_wait_p90_min: Math.round(pct(waits, 90) * 10) / 10,
      missed_connection_risk_pct: missedPct,
    };
  }

  // Compute live empirical median wait (from same-day GPS boarding gaps in active window & days)
  function computeLiveEmpiricalWait(trips, startMin, endMin, dows) {
    const byDay = {};
    for (const tr of trips) {
      if (!dows.has(tr.w)) continue;
      const bm = tr.h * 60 + tr.m;
      if (!byDay[tr.d]) byDay[tr.d] = [];
      byDay[tr.d].push(bm);
    }
    const gaps = [];
    for (const mins of Object.values(byDay)) {
      if (mins.length < 2) continue;
      mins.sort((a, b) => a - b);
      for (let i = 0; i < mins.length - 1; i++) {
        const g = mins[i + 1] - mins[i];
        if (g < 1 || g > 60) continue;
        const mid = (mins[i] + mins[i + 1]) / 2;
        if (mid >= startMin && mid <= endMin) gaps.push(g);
      }
    }
    if (gaps.length < 5) return null;
    const tot = gaps.reduce((a, b) => a + b, 0);
    let lo = 0, hi = Math.max(...gaps);
    for (let k = 0; k < 32; k++) {
      const mid = (lo + hi) / 2;
      const cdf = gaps.reduce((s, g) => s + Math.min(mid, g), 0) / tot;
      if (cdf < 0.5) lo = mid; else hi = mid;
    }
    return {
      median_wait_min: Math.round(Math.min(25, (lo + hi) / 2) * 10) / 10,
      actual_gap_median_min: Math.round(pct(gaps, 50) * 10) / 10,
      actual_gap_max_min: Math.round(Math.max(...gaps) * 10) / 10,
      gaps_n: gaps.length,
    };
  }

  // Compute live scheduled headway & wait in active [startMin, endMin] window from GTFS board times
  function computeLiveSchedHeadway(boardTimes, startMin, endMin) {
    if (!boardTimes || !boardTimes.length) return null;
    const mins = boardTimes
      .map(hhmm => parseInt(hhmm.slice(0, 2), 10) * 60 + parseInt(hhmm.slice(3, 5), 10))
      .filter(m => !Number.isNaN(m) && m >= startMin && m <= endMin)
      .sort((a, b) => a - b);
    if (!mins.length) return { buses: 0, avg_headway_min: null, avg_wait_min: null };
    let hw = null;
    if (mins.length >= 2) {
      const gaps = [];
      for (let i = 0; i < mins.length - 1; i++) {
        const g = mins[i + 1] - mins[i];
        if (g >= 1 && g <= 90) gaps.push(g);
      }
      if (gaps.length) hw = mean(gaps);
    }
    if (hw === null) hw = Math.max(5, Math.min(60, Math.max(15, endMin - startMin) / mins.length));
    return {
      buses: mins.length,
      avg_headway_min: Math.round(hw * 10) / 10,
      avg_wait_min: Math.round(Math.min(20, hw / 2) * 10) / 10,
    };
  }

  // Recompute reliability grade live for the active time window
  function computeLiveReliability(execPct, med, p90, schedMin, fallbackRel) {
    if (med == null || p90 == null) return fallbackRel || { grade: '—', score: null, breakdown: {} };
    const execScore = execPct != null ? Math.max(0, Math.min(100, execPct)) : 90;
    const spread = Math.max(0, p90 - med);
    const predScore = Math.max(0, Math.min(100, 100 - spread * 4.2));
    const overrunRatio = schedMin > 0 ? Math.max(0, (med - schedMin) / schedMin) : 0;
    const schedScore = Math.max(0, Math.min(100, 100 - overrunRatio * 85));
    const score = Math.round((0.35 * execScore + 0.40 * predScore + 0.25 * schedScore) * 10) / 10;
    const grade = score >= 90 ? 'A+' : score >= 82 ? 'A' : score >= 74 ? 'B+' : score >= 66 ? 'B' : score >= 56 ? 'C' : score >= 45 ? 'D' : 'F';
    return {
      grade,
      score,
      breakdown: {
        execution: Math.round(execScore),
        predictability: Math.round(predScore),
        schedule_honesty: Math.round(schedScore),
      },
    };
  }

  // Normalize Stop-mode analysis item OR Address-mode itinerary item into a unified view model!
  function normalizeItems(bundle) {
    const arr = dirArrow();
    const timedExit = $('chkTimedExit') && $('chkTimedExit').checked;
    if (bundle.mode === 'address') {
      const mapped = (bundle.itineraries || []).map(it => {
        const baseWait = Number(it.initial_wait_min || 0);
        const leg0 = it.legs[0];
        const leg0BoardTimes = getActiveBoardTimes(leg0, STATE.dows);
        const liveSchedHw = computeLiveSchedHeadway(leg0BoardTimes, STATE.startMin, STATE.endMin);
        const hwActive = liveSchedHw && liveSchedHw.avg_headway_min != null
          ? liveSchedHw.avg_headway_min
          : (leg0.headway_window ? leg0.headway_window.avg_headway_min : null);
        const schedWaitActive = liveSchedHw && liveSchedHw.avg_wait_min != null
          ? liveSchedHw.avg_wait_min
          : baseWait;

        const det = it.initial_wait_details || {
          wait_min: baseWait,
          source: 'gtfs_headway',
          scheduled_wait_min: schedWaitActive,
          scheduled_headway_min: hwActive,
          stop_code: leg0.board_stop.stop_code,
          stop_name: leg0.board_stop.stop_name,
          stop_name_en: leg0.board_stop.stop_name_en || leg0.board_stop.stop_name,
        };
        // Recompute live empirical GPS median wait if active window/days differ from initial server window
        let naturalWait = schedWaitActive;
        let waitMeta = {
          ...det,
          wait_min: schedWaitActive,
          source: 'gtfs_headway',
          scheduled_headway_min: hwActive,
          scheduled_wait_min: schedWaitActive,
        };
        if (leg0.data_source === 'siri_gps') {
          const live = computeLiveEmpiricalWait(it.trips || [], STATE.startMin, STATE.endMin, STATE.dows);
          if (live) {
            naturalWait = live.median_wait_min;
            waitMeta = {
              ...waitMeta,
              wait_min: live.median_wait_min,
              source: 'siri_gps_median',
              actual_gap_median_min: live.actual_gap_median_min,
              actual_gap_max_min: live.actual_gap_max_min,
              gaps_n: live.gaps_n,
            };
          }
        }
        const activeWait = timedExit ? 2.0 : naturalWait;
        const deltaWait = activeWait - baseWait;
        const adjTrips = Math.abs(deltaWait) < 0.05
          ? (it.trips || [])
          : (it.trips || []).map(tr => ({ ...tr, dur: Math.round(Math.max(1, tr.dur + deltaWait) * 10) / 10 }));
        const baseSchedWait = det.scheduled_wait_min || baseWait;
        const targetSchedWait = timedExit ? 2.0 : schedWaitActive;
        const adjSched = Math.round(Math.max(1, it.scheduled_d2d_min - baseSchedWait + targetSchedWait) * 10) / 10;

        const winTrips = adjTrips.filter(tr => STATE.dows.has(tr.w) && (tr.h * 60 + tr.m) >= STATE.startMin && (tr.h * 60 + tr.m) <= STATE.endMin);
        const winDurs = winTrips.map(x => x.dur);
        const liveGhost = computeLiveItineraryGhost(it, STATE.startMin, STATE.endMin, STATE.dows);
        const execPct = liveGhost ? liveGhost.execution_rate_pct : null;
        const liveRel = it.data_source === 'gtfs_fallback'
          ? { grade: 'N/A', score: null, breakdown: {} }
          : (it.data_source === 'dedicated_track_gtfs'
              ? it.reliability
              : (winDurs.length >= 2
                  ? computeLiveReliability(execPct, pct(winDurs, 50), pct(winDurs, 90), adjSched, it.reliability)
                  : it.reliability));
        const liveTrStats = it.transfers === 1 ? computeLiveTransferStats(it.transfer_stats, winTrips, it.legs[1]) : null;

        return {
          isAddr: true,
          id: it.id,
          label: it.legs.length > 1
            ? it.legs.map(l => l.route_short_name).join(` ${arr} `)
            : `${leg0.route_short_name} (${leg0.agency_name})`,
          transfers: it.transfers,
          dataSource: it.data_source,
          modes: it.modes,
          reliability: liveRel,
          ghost: liveGhost,
          schedMin: adjSched,
          liveHeadwayMin: hwActive,
          totalWalkMin: it.total_walk_min,
          totalWalkM: it.total_walk_m,
          initWaitMin: activeWait,
          naturalWaitMin: naturalWait,
          timedExit,
          waitDetails: waitMeta,
          transferStats: liveTrStats,
          legs: it.legs,
          walkOrigin: it.walk_origin,
          walkTransfer: it.walk_transfer,
          walkDest: it.walk_dest,
          trips: adjTrips,
          raw: it,
        };
      });
      // Re-rank dynamically by active window & day-of-week D2D mean (real measured routes always beat gtfs_fallback!)
      mapped.sort((a, b) => {
        const aFb = a.dataSource === 'gtfs_fallback' ? 1 : 0;
        const bFb = b.dataSource === 'gtfs_fallback' ? 1 : 0;
        if (aFb !== bFb) return aFb - bFb;
        const af = filterItemTrips(a).map(x => x.dur);
        const bf = filterItemTrips(b).map(x => x.dur);
        const am = af.length ? mean(af) : 9999;
        const bm = bf.length ? mean(bf) : 9999;
        return am - bm;
      });
      return mapped;
    }
    const mappedStop = (bundle.analyses || []).map(a => {
      const boardTimes = getActiveBoardTimes(a, STATE.dows);
      const liveSchedHw = computeLiveSchedHeadway(boardTimes, STATE.startMin, STATE.endMin);
      const hwActive = liveSchedHw && liveSchedHw.avg_headway_min != null
        ? liveSchedHw.avg_headway_min
        : (a.headway_window ? a.headway_window.avg_headway_min : null);
      const trips = a.trips || [];
      const winDurs = trips
        .filter(tr => STATE.dows.has(tr.w) && (tr.h * 60 + tr.m) >= STATE.startMin && (tr.h * 60 + tr.m) <= STATE.endMin)
        .map(x => x.dur);
      const fallbackGb = a.ghost_buses.window.planned >= 5 ? a.ghost_buses.window : a.ghost_buses.overall;
      const gb = computeLiveGhostFromRecords(a.ghost_buses && a.ghost_buses.records, STATE.startMin, STATE.endMin, STATE.dows) || fallbackGb;
      const liveRel = winDurs.length >= 2
        ? computeLiveReliability(gb ? gb.execution_rate_pct : null, pct(winDurs, 50), pct(winDurs, 90), a.line.scheduled_min, a.reliability)
        : a.reliability;
      return {
        isAddr: false,
        id: String(a.line.route_id),
        label: `${T().lineWord} ${a.line.route_short_name} (${a.line.agency_name})`,
        transfers: 0,
        dataSource: 'siri_gps',
        modes: ['bus'],
        reliability: liveRel,
        ghost: gb,
        schedMin: a.line.scheduled_min,
        liveHeadwayMin: hwActive,
        totalWalkMin: a.walk_min || 0,
        totalWalkM: a.line.total_walk_m || 0,
        initWaitMin: (liveSchedHw && liveSchedHw.avg_wait_min != null) ? liveSchedHw.avg_wait_min : (a.headway_window.avg_wait_min || 0),
        transferStats: null,
        legs: [{
          ...a.line,
          mode: 'bus',
          data_source: 'siri_gps',
          headway_window: a.headway_window,
          segments: a.segments,
          route_map_stops: a.route_map_stops,
          schedule_board_times: a.schedule_board_times,
          schedule_board_times_friday: a.schedule_board_times_friday || [],
        }],
        walkOrigin: null,
        walkTransfer: null,
        walkDest: null,
        trips,
        raw: a,
      };
    });
    // Also re-rank Stop-mode lines dynamically by filtered effective mean!
    mappedStop.sort((a, b) => {
      const af = filterItemTrips(a).map(x => x.dur);
      const bf = filterItemTrips(b).map(x => x.dur);
      const am = af.length ? (mean(af) + (a.totalWalkMin || 0) + (a.initWaitMin || 0)) : 9999;
      const bm = bf.length ? (mean(bf) + (b.totalWalkMin || 0) + (b.initWaitMin || 0)) : 9999;
      return am - bm;
    });
    return mappedStop;
  }

  function filterItemTrips(item) {
    return item.trips.filter(tr => {
      const tm = tr.h * 60 + tr.m;
      return STATE.dows.has(tr.w) && tm >= STATE.startMin && tm <= STATE.endMin;
    });
  }

  function getCarWindowStats(car, startMin, endMin) {
    if (!car || !car.hourly) return null;
    const availH = Object.keys(car.hourly).map(Number).sort((a, b) => a - b);
    if (!availH.length) return null;

    // Interpolate smoothly along the exact [startMin, endMin] window (every 15 min)
    // so e.g. 07:30-08:45 isn't dragged down by 07:00 pre-rush traffic!
    const interpAt = (minOfDay, field) => {
      const hr = Math.max(availH[0], Math.min(availH[availH.length - 1], minOfDay / 60));
      let lo = availH[0], hi = availH[availH.length - 1];
      for (const h of availH) {
        if (h <= hr) lo = h;
        if (h >= hr) { hi = h; break; }
      }
      const va = car.hourly[String(lo)][field];
      const vb = car.hourly[String(hi)][field];
      if (va == null || vb == null) return va ?? vb ?? null;
      if (lo === hi) return va;
      return va + ((hr - lo) / (hi - lo)) * (vb - va);
    };

    const sClamped = Math.max(availH[0] * 60, Math.min(availH[availH.length - 1] * 60, startMin));
    const eClamped = Math.max(sClamped, Math.min(availH[availH.length - 1] * 60, endMin));
    const sampleMins = [];
    for (let m = sClamped; m <= eClamped; m += 15) sampleMins.push(m);
    if (!sampleMins.length || sampleMins[sampleMins.length - 1] < eClamped) sampleMins.push(eClamped);

    const park = STATE.carParkingMin || 0;
    const hist = mean(sampleMins.map(m => interpAt(m, 'historic_min')).filter(v => v != null));
    const free = mean(sampleMins.map(m => interpAt(m, 'no_traffic_min')).filter(v => v != null));
    const pessVals = sampleMins.map(m => interpAt(m, 'pessimistic_min')).filter(v => v != null);
    const pess = pessVals.length ? mean(pessVals) : null;
    const delay = Math.max(0, hist - free);
    return {
      provider: car.provider || 'tomtom',
      fallbackReason: car.fallback_reason || null,
      historicMin: Math.round(hist * 10) / 10,
      pessimisticMin: pess != null ? Math.round(pess * 10) / 10 : null,
      freeFlowMin: Math.round(free * 10) / 10,
      delayMin: Math.round(delay * 10) / 10,
      totalMin: Math.round((hist + park) * 10) / 10,
      pessTotalMin: pess != null ? Math.round((pess + park) * 10) / 10 : null,
      distKm: car.distance_km,
    };
  }

  function getEffectiveCarProfile(car, dows) {
    if (!car || !car.hourly) return null;
    const activeDays = ALL_DOWS.filter(d => dows.has(d));
    const byDow = car.by_dow || {};
    const matched = activeDays.filter(d => byDow[d] && byDow[d].hourly);
    const missing = activeDays.filter(d => !(byDow[d] && byDow[d].hourly));

    // Every active day has a dedicated cached/fetched profile
    if (activeDays.length && missing.length === 0) {
      if (matched.length === 1) {
        const p = byDow[matched[0]];
        return {
          ...car,
          ...p,
          route_coords: car.route_coords,
          isDaySpecific: true,
          matchedDays: matched,
          missingDays: [],
        };
      }
      const avgHourly = {};
      for (let h = 6; h <= 21; h++) {
        const hk = String(h);
        const entries = matched.map(d => byDow[d].hourly[hk]).filter(Boolean);
        if (!entries.length) continue;
        const hist = mean(entries.map(e => e.historic_min));
        const free = mean(entries.map(e => e.no_traffic_min));
        const pessList = entries.map(e => e.pessimistic_min).filter(v => v != null);
        const pess = pessList.length === entries.length ? mean(pessList) : null;
        avgHourly[hk] = {
          historic_min: Math.round(hist * 10) / 10,
          pessimistic_min: pess != null ? Math.round(pess * 10) / 10 : null,
          no_traffic_min: Math.round(free * 10) / 10,
          delay_min: Math.round(Math.max(0, hist - free) * 10) / 10,
          dist_km: entries[0].dist_km,
        };
      }
      return {
        ...car,
        hourly: avgHourly,
        isDaySpecific: true,
        matchedDays: matched,
        missingDays: [],
      };
    }

    // Direct match on car.day_type when a single day is selected
    if (activeDays.length === 1 && car.day_type === activeDays[0]) {
      return { ...car, isDaySpecific: true, matchedDays: activeDays, missingDays: [] };
    }

    return { ...car, isDaySpecific: false, matchedDays: matched, missingDays: missing };
  }

  async function loadMissingCarDows(missingDays) {
    if (SNAP || STATE.carDowLoading) return;
    const b = STATE.bundle;
    const car = b && b.car_comparison;
    if (!car || !missingDays.length) return;
    const olat = car.origin_lat ?? (b.origin && b.origin.lat);
    const olon = car.origin_lon ?? (b.origin && b.origin.lon);
    const dlat = car.dest_lat ?? (b.dest && b.dest.lat);
    const dlon = car.dest_lon ?? (b.dest && b.dest.lon);
    if (olat == null || olon == null || dlat == null || dlon == null) return;

    STATE.carDowLoading = true;
    const btn = $('btnLoadCarDow');
    if (btn) {
      btn.disabled = true;
      btn.textContent = T().carLoadingDow;
    }
    try {
      const results = await Promise.all(
        missingDays.map(async day => {
          const q = new URLSearchParams({
            olat: String(olat),
            olon: String(olon),
            dlat: String(dlat),
            dlon: String(dlon),
            day_type: day,
          });
          if (STATE.activeJobId) q.set('job_id', STATE.activeJobId);
          const prof = await apiJson(`/api/car/profile?${q}`);
          return [day, prof];
        })
      );
      if (!car.by_dow) car.by_dow = {};
      for (const [day, prof] of results) {
        if (prof && prof.hourly) {
          car.by_dow[day] = {
            provider: prof.provider,
            has_range: !!prof.has_range,
            day_type: day,
            distance_km: prof.distance_km,
            no_traffic_min: prof.no_traffic_min,
            peak_min: prof.peak_min,
            hourly: prof.hourly,
          };
        }
      }
    } catch (e) {
      console.error('Failed to load day-specific car profile:', e);
    } finally {
      STATE.carDowLoading = false;
      if (STATE.bundle) renderResults();
    }
  }

  function renderCarCompare(active, filtered) {
    const bar = $('carCompareBar');
    const rawCar = STATE.bundle && STATE.bundle.car_comparison;
    const car = getEffectiveCarProfile(rawCar, STATE.dows);
    const cw = getCarWindowStats(car, STATE.startMin, STATE.endMin);
    if (!cw) {
      bar.classList.add('hidden');
      return;
    }
    const t = T();
    const winStr = `${fmtMin(STATE.startMin)}–${fmtMin(STATE.endMin)}`;
    const durs = filtered && filtered.length ? filtered.map(x => x.dur) : [];
    const transitAvg = durs.length ? mean(durs) : null;
    const transitP90 = durs.length ? pct(durs, 90) : null;

    const hasWorst = cw.pessTotalMin != null && cw.pessTotalMin > cw.totalMin + 0.5;
    const carRefMin = hasWorst ? cw.pessTotalMin : cw.totalMin;

    const verdictFor = transitMin => {
      const diff = transitMin - carRefMin;
      if (diff <= -2.0) return { cls: 'transit-wins', text: t.carVerdictTransitWins(Math.abs(diff).toFixed(1), hasWorst) };
      if (diff >= 2.0) return { cls: 'car-wins', text: t.carVerdictCarWins(diff.toFixed(1), hasWorst) };
      return { cls: 'tie', text: t.carVerdictTie(hasWorst) };
    };

    let verdictHtml = '';
    if (transitAvg !== null) {
      const vAvg = verdictFor(transitAvg);
      const vP90 = transitP90 != null ? verdictFor(transitP90) : null;
      const tipTxt = t.carVerdictTip(
        transitAvg.toFixed(1),
        (transitP90 ?? transitAvg).toFixed(1),
        cw.totalMin.toFixed(1),
        hasWorst ? cw.pessTotalMin.toFixed(1) : null,
      );
      const p90Line = vP90 ? `<div class="car-verdict-p90">${t.carVerdictP90(transitP90.toFixed(1), vP90.text)}</div>` : '';
      verdictHtml = `<div class="car-verdict-wrap"><span class="car-verdict ${vAvg.cls}" title="${tipTxt}">${vAvg.text}</span>${p90Line}</div>`;
    }

    const srcTag = cw.provider === 'google_routes'
      ? t.carSourceGoogle
      : (cw.fallbackReason ? t.carSourceFallback : t.carSourceTag);
    const activeDays = ALL_DOWS.filter(d => STATE.dows.has(d));
    const availDays = getBundleAvailableDows(STATE.bundle);
    const isSubset = activeDays.length < availDays.length || activeDays.includes('Fri') || activeDays.length === 1;
    let dowTagHtml = '';
    let loadDowBtnHtml = '';
    if (car.isDaySpecific) {
      const lbl = car.matchedDays.length === 1
        ? t.dowFull[car.matchedDays[0]]
        : car.matchedDays.map(d => t.dowShort[d]).join(', ');
      dowTagHtml = `<span class="car-dow-tag">${t.carDowExact(lbl)}</span>`;
    } else if (isSubset) {
      dowTagHtml = `<span class="car-dow-tag baseline">${t.carDowBaseline}</span>`;
      const missing = car.missingDays || [];
      if (!SNAP && missing.length >= 1 && missing.length <= 3) {
        const btnLbl = missing.length === 1
          ? t.carLoadDowOne(t.dowFull[missing[0]])
          : t.carLoadDowMulti;
        loadDowBtnHtml = `<button class="pill car-load-dow-btn" id="btnLoadCarDow"${STATE.carDowLoading ? ' disabled' : ''}>${STATE.carDowLoading ? t.carLoadingDow : btnLbl}</button>`;
      }
    }
    const timeDisplay = cw.pessTotalMin != null && cw.pessTotalMin > cw.totalMin + 0.5
      ? `<span class="ltr">${Math.round(cw.totalMin)}–${Math.round(cw.pessTotalMin)}</span> <span style="font-size:13px;font-weight:700">${t.minUnit}</span>`
      : `<span class="ltr">${cw.totalMin.toFixed(1)}</span> <span style="font-size:13px;font-weight:700">${t.minUnit}</span>`;
    const subExtra = cw.pessTotalMin != null && cw.pessTotalMin > cw.totalMin + 0.5
      ? ` • ${t.carRangeSub(cw.totalMin.toFixed(1), cw.pessTotalMin.toFixed(1))}`
      : '';

    const parkOpts = [0, 5, 10];
    bar.innerHTML = `
      <div class="car-left">
        <div class="car-icon-box" aria-hidden="true">🚗</div>
        <div>
          <div style="font-size:14.5px;font-weight:800;display:flex;align-items:center;flex-wrap:wrap;gap:4px">
            <span>${t.carTitle}</span>
            <span class="car-src-tag" title="${cw.fallbackReason || ''}">${srcTag}</span>
            ${dowTagHtml}
            ${loadDowBtnHtml}
          </div>
          <div class="car-meta-sub">
            <span class="ltr">${winStr}</span> • ${t.carDist(cw.distKm)} • ${t.carFreeFlow(cw.freeFlowMin.toFixed(1), cw.delayMin.toFixed(1))}${subExtra}
          </div>
        </div>
      </div>
      <div class="car-center">
        <div>
          <div class="car-time-val">${timeDisplay}</div>
        </div>
        <div class="car-park-box" id="carParkPills">
          <span>${t.carParkLbl}</span>
          ${parkOpts.map(p => `<button class="pill ${STATE.carParkingMin === p ? 'active' : ''}" data-park="${p}" style="padding:3px 8px;font-size:11.5px">+${p}${t.minShort}</button>`).join('')}
        </div>
        ${verdictHtml}
      </div>
    `;
    bar.classList.remove('hidden');

    bar.querySelectorAll('button[data-park]').forEach(btn => {
      btn.addEventListener('click', () => {
        STATE.carParkingMin = parseInt(btn.dataset.park, 10) || 0;
        savePrefs();
        renderResults();
      });
    });
    const loadBtn = $('btnLoadCarDow');
    if (loadBtn) {
      loadBtn.addEventListener('click', () => loadMissingCarDows(car.missingDays || []));
    }
  }

  function renderResults() {
    const b = STATE.bundle;
    const t = T();
    syncDowPills();
    const items = normalizeItems(b);
    if (!items.length) {
      $('resultsArea').classList.remove('hidden');
      renderCarCompare(null, []);
      $('leaderGrid').innerHTML = `<div class="card" style="grid-column:1/-1;text-align:center;color:var(--muted)">${t.noItins}</div>`;
      $('kpiGrid').innerHTML = '';
      $('journeyStrip').classList.add('hidden');
      if ($('fallbackBanner')) $('fallbackBanner').classList.add('hidden');
      if (SNAP) renderSnapshotSummary();
      return;
    }

    if (STATE.activeId != null) {
      const idxById = items.findIndex(x => String(x.id) === String(STATE.activeId));
      STATE.activeIdx = idxById >= 0 ? idxById : 0;
    } else if (STATE.activeIdx >= items.length) {
      STATE.activeIdx = 0;
    }
    const active = items[STATE.activeIdx];
    const filtered = filterItemTrips(active);

    $('leaderTitle').textContent = active.isAddr ? t.leaderTitleAddr : t.leaderTitleStop;
    $('hourlyTitle').textContent = active.isAddr ? t.hourlyTitleAddr : t.hourlyTitleStop;

    const holNote = b.skipped_holidays && b.skipped_holidays.length ? ` • ${t.skippedHol(b.skipped_holidays.length)}` : '';
    const distNote = b.straight_km ? ` • ${b.straight_km} km` : '';
    const winTag = `<span class="ltr" style="font-weight:700;color:var(--accent)">${fmtMin(STATE.startMin)}–${fmtMin(STATE.endMin)}</span>`;
    const availDows = getBundleAvailableDows(b);
    const activeDowsList = availDows.filter(d => STATE.dows.has(d));
    const isDowFiltered = activeDowsList.length < availDows.length;
    const totDates = (b.dates || []).length;
    const matchedDates = getFilteredDatesCount(b, STATE.dows);
    const daysSummaryHtml = isDowFiltered
      ? `<span class="dow-active-badge">${t.dowFilteredSummary(matchedDates, totDates, activeDowsList.map(d => t.dowShort[d]).join(', '))}</span>`
      : `${totDates}d`;
    const dateSpan = totDates ? ` (<span class="ltr">${b.dates[0]} → ${b.dates[totDates - 1]}</span>)` : '';
    $('resultMetaSummary').innerHTML = `${winTag} • ${daysSummaryHtml}${dateSpan}${distNote}${holNote}`;
    if ($('liveDowBar')) $('liveDowBar').classList.toggle('filtered', isDowFiltered);

    renderCarCompare(active, filtered);
    renderLeaderboard(items);
    renderJourneyStrip(active, filtered);
    const fbBanner = $('fallbackBanner');
    if (fbBanner) {
      if (active.dataSource === 'gtfs_fallback') {
        fbBanner.innerHTML = t.fallbackWarnFull;
        fbBanner.classList.remove('hidden');
      } else if (active.dataSource === 'partial_gtfs_fallback') {
        fbBanner.innerHTML = t.fallbackWarnPartial;
        fbBanner.classList.remove('hidden');
      } else {
        fbBanner.classList.add('hidden');
        fbBanner.innerHTML = '';
      }
    }
    renderKPIs(active, filtered);
    renderOptimizer(active);
    renderHourlyChart(items);
    renderSegmentsAndMap(active, filtered);
    renderHalfHourChart(active);
    renderHistogram(filtered);
    renderDowChart(active);
    renderSchedule(active);
    renderTable(active, filtered);
    if (SNAP) renderSnapshotSummary();
  }

  function srcBadgeHtml(ds) {
    const t = T();
    if (ds === 'dedicated_track_gtfs') return `<span class="src-badge src-rail">${t.srcRail}</span>`;
    if (ds === 'hybrid_gps_rail') return `<span class="src-badge src-hybrid">${t.srcHybrid}</span>`;
    if (ds === 'gtfs_fallback') return `<span class="src-badge src-fallback">${t.srcFallback}</span>`;
    if (ds === 'partial_gtfs_fallback') return `<span class="src-badge src-hybrid">${t.srcPartialFallback}</span>`;
    return `<span class="src-badge src-gps">${t.srcGps}</span>`;
  }

  function renderLeaderboard(items) {
    const t = T();
    const grid = $('leaderGrid');
    grid.innerHTML = items.map((it, idx) => {
      const f = filterItemTrips(it);
      const durs = f.map(x => x.dur);
      const avg = durs.length ? mean(durs) : null;
      const p90 = durs.length ? pct(durs, 90) : null;
      const rideVals = f.map(x => x.ride_min ?? x.dur);
      const rideAvg = rideVals.length ? mean(rideVals) : null;
      const gCls = 'grade-' + (it.reliability.grade || 'C')[0];
      const legBadges = it.legs.map(l =>
        `<span class="line-num-badge" style="background:${l.mode !== 'bus' ? 'var(--purple)' : LINE_COLORS[idx % LINE_COLORS.length]}">${modeIcon(l.mode)} ${l.route_short_name}</span>`
      ).join(`<span style="color:var(--muted);font-weight:800">${dirArrow()}</span>`);

      const thirdColLbl = it.transfers > 0 ? t.transferWaitShort : t.headwayShort;
      const liveTrWait = f.length ? mean(f.map(x => x.transfer_wait_min || 0)) : (it.transferStats ? it.transferStats.actual_wait_mean_min : null);
      const liveHw = it.liveHeadwayMin ?? (it.legs[0].headway_window ? it.legs[0].headway_window.avg_headway_min : null);
      const thirdColVal = it.transfers > 0
        ? (liveTrWait !== null ? `${Number(liveTrWait).toFixed(1)} ${t.minShort}` : '—')
        : (liveHw ? t.everyMin(liveHw) : '—');

      return `
        <div class="leader-card ${idx === STATE.activeIdx ? 'active' : ''}" data-idx="${idx}">
          ${idx === 0 && items.length > 1 && it.dataSource !== 'gtfs_fallback' ? `<span class="winner-tag">${t.winnerTag}</span>` : ''}
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:8px">
            <div>
              <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;margin-bottom:4px">${legBadges}</div>
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                ${srcBadgeHtml(it.dataSource)}
                <span style="font-size:11px;color:var(--muted)">${it.transfers ? t.transferTag : t.directTag}</span>
              </div>
            </div>
            <span class="grade-badge ${gCls}">${it.reliability.grade}</span>
          </div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;font-size:12px">
            <div><div style="color:var(--muted)">${it.isAddr ? t.doorToDoor : t.rideAvg}</div><strong style="color:var(--accent);font-size:14px">${avg !== null ? avg.toFixed(1) + ' ' + t.minShort : '—'}</strong></div>
            <div><div style="color:var(--muted)">${t.p90Short}</div><strong style="color:var(--accent-2)">${p90 !== null ? p90.toFixed(1) + ' ' + t.minShort : '—'}</strong></div>
            <div><div style="color:var(--muted)">${t.walkShort}</div><strong>${it.totalWalkMin > 0 ? it.totalWalkMin + ' ' + t.minShort : '0'}</strong></div>
            <div><div style="color:var(--muted)">${t.rideAvg}</div><strong>${rideAvg !== null ? rideAvg.toFixed(1) + ' ' + t.minShort : '—'}</strong></div>
            <div><div style="color:var(--muted)">${thirdColLbl}</div><strong>${thirdColVal}</strong></div>
            <div><div style="color:var(--muted)">${t.ghostShort}</div><strong>${it.ghost && it.ghost.ghost_rate_pct !== null ? it.ghost.ghost_rate_pct + '%' : '—'}</strong></div>
          </div>
        </div>
      `;
    }).join('');

    grid.querySelectorAll('.leader-card').forEach(card => {
      card.addEventListener('click', () => {
        STATE.activeIdx = parseInt(card.dataset.idx, 10);
        STATE.activeId = items[STATE.activeIdx] ? items[STATE.activeIdx].id : null;
        renderResults();
      });
    });
  }

  function renderJourneyStrip(it, filtered) {
    const strip = $('journeyStrip');
    if (!it.isAddr) { strip.classList.add('hidden'); return; }
    const t = T();
    const arr = dirArrow();
    strip.classList.remove('hidden');

    const steps = [];
    if (it.raw.walk_origin_min > 0) {
      steps.push({ cls: 'walk', html: `🚶 ${t.walkToStopStep(it.raw.walk_origin_min, it.raw.walk_origin.dist_m)}` });
    }
    if (it.initWaitMin > 0) {
      const wd = it.waitDetails || {};
      const stopDisp = `${STATE.lang === 'en' ? (wd.stop_name_en || wd.stop_name || '') : (wd.stop_name || '')}${wd.stop_code ? ` #${wd.stop_code}` : ''}`;
      const winStr = `${fmtMin(STATE.startMin)}–${fmtMin(STATE.endMin)}`;
      let waitHtml, waitTip, waitCls;
      if (it.timedExit) {
        waitCls = 'wait-timed';
        waitHtml = `⏳ ${t.waitTimedStep()}`;
        waitTip = t.waitTipTimed(stopDisp, it.naturalWaitMin.toFixed(1), wd.actual_gap_median_min);
      } else if (wd.source === 'siri_gps_median' && wd.actual_gap_median_min) {
        waitCls = 'wait-info';
        waitHtml = `⏳ ${t.waitGpsStep(it.initWaitMin.toFixed(1), wd.actual_gap_median_min)}`;
        waitTip = t.waitTipGps(stopDisp, winStr, it.initWaitMin.toFixed(1), wd.actual_gap_median_min, wd.actual_gap_max_min, wd.gaps_n, wd.scheduled_wait_min, wd.scheduled_headway_min);
      } else {
        waitCls = 'wait-info';
        waitHtml = `⏳ ${t.waitSchedStep(it.initWaitMin.toFixed(1), wd.scheduled_headway_min)}`;
        waitTip = t.waitTipSched(stopDisp, winStr, it.initWaitMin.toFixed(1), wd.scheduled_headway_min);
      }
      steps.push({ cls: waitCls, html: waitHtml, tip: waitTip });
    }

    it.legs.forEach((leg, i) => {
      const cls = leg.mode === 'bus' ? 'bus' : 'rail';
      const lDur = it.transfers === 0
        ? (filtered.length ? mean(filtered.map(x => x.ride_min)).toFixed(1) : leg.scheduled_min)
        : (filtered.length ? mean(filtered.map(x => i === 0 ? x.ride1_min : x.ride2_min)).toFixed(1) : leg.scheduled_min);
      steps.push({
        cls,
        html: `${modeIcon(leg.mode)} ${leg.route_short_name} (${leg.agency_name}): <b>${lDur} ${t.minShort}</b> <span style="font-weight:400;color:var(--muted)">(${stopLabel(leg.board_stop)} ${arr} ${stopLabel(leg.alight_stop)})</span>`,
      });

      if (i === 0 && it.transfers === 1 && it.transferStats) {
        const hub = STATE.lang === 'en' ? it.transferStats.hub_name_en : it.transferStats.hub_name;
        const tw = filtered.length ? mean(filtered.map(x => x.transfer_wait_min)).toFixed(1) : (it.transferStats.actual_wait_mean_min ?? '—');
        steps.push({ cls: 'transfer', html: `🔄 ${t.transferStep(hub, tw, it.transferStats.missed_connection_risk_pct)}` });
      }
    });

    if (it.raw.walk_dest_min > 0) {
      steps.push({ cls: 'walk', html: `🚶 ${t.walkToDestStep(it.raw.walk_dest_min, it.raw.walk_dest.dist_m)}` });
    }

    strip.innerHTML = steps
      .map((st, idx) => `<span class="j-step ${st.cls}"${st.tip ? ` data-wtip="${encodeURIComponent(st.tip)}"` : ''}><span class="j-num">${idx + 1}</span>${st.html}</span>`)
      .join(`<span class="j-arrow" aria-hidden="true">${arr}</span>`);

    strip.querySelectorAll('[data-wtip]').forEach(el => {
      el.addEventListener('mousemove', e => showTip(e, decodeURIComponent(el.dataset.wtip)));
      el.addEventListener('mouseleave', hideTip);
    });
  }

  function renderKPIs(it, filtered) {
    const t = T();
    const durs = filtered.map(x => x.dur);
    if (!durs.length) {
      $('kpiGrid').innerHTML = `<div class="kpi"><div class="kpi-label">${t.noData}</div><div class="kpi-val">0</div></div>`;
      return;
    }
    const avg = mean(durs), med = pct(durs, 50), p25 = pct(durs, 25), p75 = pct(durs, 75), p90 = pct(durs, 90);
    const delta = avg - it.schedMin;
    const pctOver = Math.round((delta / Math.max(1, it.schedMin)) * 100);
    const rel = it.reliability;
    const gCls = 'grade-' + (rel.grade || 'C')[0];
    const gb = it.ghost;

    const fifthCard = it.transfers === 1 && it.transferStats
      ? `<div class="kpi">
          <div class="kpi-label">${t.kpiTransfer}</div>
          <div class="kpi-val" style="color:var(--accent-2)"><span class="ltr">${mean(filtered.map(x => x.transfer_wait_min)).toFixed(1)}</span> <span style="font-size:14px">${t.minUnit}</span></div>
          <div class="kpi-sub">${t.kpiTransferSub(pct(filtered.map(x => x.transfer_wait_min), 90).toFixed(1), it.transferStats.missed_connection_risk_pct)}</div>
        </div>`
      : `<div class="kpi">
          <div class="kpi-label">${t.kpiGhost}</div>
          <div class="kpi-val" style="color:${(gb && gb.ghost_rate_pct > 8) ? 'var(--red)' : 'var(--green)'}">
            ${gb && gb.ghost_rate_pct !== null ? `<span class="ltr">${gb.ghost_rate_pct}%</span>` : '—'}
          </div>
          <div class="kpi-sub">${gb && gb.planned ? t.kpiGhostSub(gb.executed, gb.planned, gb.avg_terminus_delay_min) : (it.dataSource === 'gtfs_fallback' ? t.srcFallback : t.srcRail)}</div>
        </div>`;

    $('kpiGrid').innerHTML = `
      <div class="kpi highlight">
        <div class="kpi-label">${it.isAddr ? t.kpiD2dAvg : t.kpiAvg}</div>
        <div class="kpi-val" style="color:var(--accent)"><span class="ltr">${avg.toFixed(1)}</span> <span style="font-size:14px">${t.minUnit}</span></div>
        <div class="kpi-sub">N = ${durs.length} • σ = ${std(durs).toFixed(1)} ${t.minShort}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">${t.kpiMed}</div>
        <div class="kpi-val"><span class="ltr">${med.toFixed(1)}</span> <span style="font-size:14px">${t.minUnit}</span></div>
        <div class="kpi-sub">${t.kpiIqr(p25.toFixed(1), p75.toFixed(1))}</div>
      </div>
      <div class="kpi warn">
        <div class="kpi-label">${t.kpiP90}</div>
        <div class="kpi-val" style="color:var(--accent-2)"><span class="ltr">${p90.toFixed(1)}</span> <span style="font-size:14px">${t.minUnit}</span></div>
        <div class="kpi-sub">${t.kpiP90Sub}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">${t.kpiGrade}</div>
        <div class="kpi-val" style="display:flex;align-items:center;gap:10px">
          <span class="grade-badge ${gCls}">${rel.grade}</span>
          <span style="font-size:18px;color:var(--muted)">${rel.score ?? '—'}/100</span>
        </div>
        <div class="kpi-sub">${rel.breakdown && rel.breakdown.execution !== undefined ? t.kpiGradeSub(rel.breakdown.execution, rel.breakdown.predictability, rel.breakdown.schedule_honesty) : ''}</div>
      </div>
      ${fifthCard}
      <div class="kpi">
        <div class="kpi-label">${t.kpiOverrun(it.schedMin)}</div>
        <div class="kpi-val" style="color:${delta > 10 ? 'var(--red)' : (delta > 4 ? 'var(--amber)' : 'var(--green)')}">
          <span class="ltr">${delta >= 0 ? '+' : ''}${delta.toFixed(1)}</span> <span style="font-size:14px">${t.minUnit}</span>
        </div>
        <div class="kpi-sub">${t.kpiOverrunSub(pctOver)}</div>
      </div>
    `;
  }

  function renderOptimizer(it) {
    const t = T(), card = $('optimizerCard');
    const dayTrips = it.trips.filter(tr => STATE.dows.has(tr.w));
    const targetTrips = dayTrips.filter(tr => { const tm = tr.h * 60 + tr.m; return tm >= STATE.startMin && tm <= STATE.endMin; });
    if (targetTrips.length < 3 || (STATE.startMin === 0 && STATE.endMin >= 23 * 60) || it.dataSource === 'dedicated_track_gtfs' || it.dataSource === 'gtfs_fallback') {
      card.classList.add('hidden'); return;
    }
    const targetMean = mean(targetTrips.map(x => x.dur));
    const lo = Math.max(5 * 60, Math.floor((STATE.startMin - 45) / 30) * 30);
    const hi = Math.min(22 * 60, Math.ceil((STATE.endMin + 45) / 30) * 30);
    const wins = [];
    for (let s = lo; s < hi; s += 30) {
      const vals = dayTrips.filter(tr => { const tm = tr.h * 60 + tr.m; return tm >= s && tm < s + 30; }).map(x => x.dur);
      if (vals.length >= 3) wins.push({ lbl: `${fmtMin(s)}–${fmtMin(s + 30)}`, m: mean(vals), p90: pct(vals, 90) });
    }
    if (!wins.length) { card.classList.add('hidden'); return; }
    const best = wins.reduce((a, w) => (w.m < a.m ? w : a), wins[0]);
    const save = targetMean - best.m;
    card.classList.remove('hidden');
    card.innerHTML = `
      <div style="font-weight:800;font-size:14px;margin-bottom:4px;color:var(--green)">⚡ ${t.optTitle}</div>
      <div style="font-size:13.5px">${save >= 1.5 ? t.optSavings(best.lbl, save.toFixed(1), best.m.toFixed(1), best.p90.toFixed(1)) : t.optAlreadyBest(targetMean.toFixed(1))}</div>
      <div class="chips" style="margin-top:8px">
        ${wins.map(w => `<span class="chip" style="${w.lbl === best.lbl ? 'border-color:var(--green);color:var(--green);background:rgba(34,197,94,0.14)' : ''}">${w.lbl}: ${w.m.toFixed(1)}${t.minShort}</span>`).join('')}
      </div>
    `;
  }

  function renderHourlyChart(items) {
    const t = T();
    const hours = []; for (let h = 6; h <= 21; h++) hours.push(h);
    const series = items.map((it, idx) => ({
      idx,
      name: it.label,
      color: LINE_COLORS[idx % LINE_COLORS.length],
      isRail: it.dataSource === 'dedicated_track_gtfs',
      pts: hours.map(h => {
        const vals = it.trips.filter(tr => STATE.dows.has(tr.w) && tr.h === h).map(x => x.dur);
        return {
          h, n: vals.length,
          mean: vals.length ? mean(vals) : null,
          med: vals.length ? pct(vals, 50) : null,
          p25: vals.length ? pct(vals, 25) : null,
          p75: vals.length ? pct(vals, 75) : null,
          p90: vals.length ? pct(vals, 90) : null,
        };
      }),
    }));

    const car = getEffectiveCarProfile(STATE.bundle && STATE.bundle.car_comparison, STATE.dows);
    const park = STATE.carParkingMin || 0;
    const carProv = car ? (car.provider || 'tomtom') : 'tomtom';
    const carPts = car && car.hourly
      ? hours.map(h => {
          const r = car.hourly[String(h)];
          if (!r) return null;
          return {
            h,
            total: Math.round((r.historic_min + park) * 10) / 10,
            pess: r.pessimistic_min != null ? Math.round((r.pessimistic_min + park) * 10) / 10 : null,
            free: r.no_traffic_min,
            delay: r.delay_min,
            km: r.dist_km,
            park,
            prov: carProv,
          };
        })
      : [];
    const carHasRange = carPts.some(p => p && p.pess != null && p.pess > p.total + 0.3);
    const carVals = carPts.filter(Boolean).flatMap(p => (p.pess != null ? [p.total, p.pess] : [p.total]));

    const allMeans = [...series.flatMap(s => s.pts.filter(p => p.mean !== null).map(p => p.mean)), ...carVals];
    const actSched = items[STATE.activeIdx].schedMin;
    const yMin = Math.max(0, Math.floor(Math.min(...allMeans, actSched) / 5) * 5 - 5);
    const yMax = Math.max(30, Math.ceil((Math.max(...allMeans, 25) + 5) / 5) * 5);

    $('hourlyLegend').innerHTML = series.map(s => `
      <span class="legend-item"><span class="dot" style="background:${s.color}"></span>${s.name}</span>
    `).join('')
      + (carVals.length ? `<span class="legend-item"><span class="dot" style="background:#e11d48"></span>${carHasRange ? t.carChartLblRange(park) : t.carChartLbl(park)}</span>` : '')
      + `<span class="legend-item"><span class="dot" style="background:var(--green)"></span>${t.gtfsLine(actSched)}</span>`;

    const W = 1140, H = 290, pad = { l: 50, r: 22, t: 22, b: 36 };
    const xPos = i => pad.l + (i / (hours.length - 1)) * (W - pad.l - pad.r);
    const yPos = v => pad.t + ((yMax - v) / (yMax - yMin)) * (H - pad.t - pad.b);

    let svg = `<svg viewBox="0 0 ${W} ${H}">`;
    const sH = Math.max(6, Math.min(21, STATE.startMin / 60));
    const eH = Math.max(6, Math.min(21, STATE.endMin / 60));
    if (eH > sH && !(STATE.startMin === 0 && STATE.endMin >= 23 * 60)) {
      const x1 = pad.l + ((sH - 6) / 15) * (W - pad.l - pad.r);
      const x2 = pad.l + ((eH - 6) / 15) * (W - pad.l - pad.r);
      svg += `<rect x="${x1}" y="${pad.t}" width="${Math.max(5, x2 - x1)}" height="${H - pad.t - pad.b}" fill="rgba(56,189,248,0.11)" />`;
    }

    const step = (yMax - yMin) > 40 ? 10 : 5;
    for (let y = yMin; y <= yMax; y += step) {
      const yp = yPos(y);
      svg += `<line x1="${pad.l}" y1="${yp}" x2="${W - pad.r}" y2="${yp}" stroke="var(--border)" stroke-dasharray="3,4" />`;
      svg += `<text x="${pad.l - 8}" y="${yp + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${y}${t.minShort}</text>`;
    }
    hours.forEach((h, i) => {
      svg += `<text x="${xPos(i)}" y="${H - 12}" text-anchor="middle" font-size="11" fill="var(--muted)">${String(h).padStart(2, '0')}:00</text>`;
    });

    const ys = yPos(actSched);
    svg += `<line x1="${pad.l}" y1="${ys}" x2="${W - pad.r}" y2="${ys}" stroke="var(--green)" stroke-width="2" stroke-dasharray="6,5" />`;

    if (carVals.length) {
      if (carHasRange) {
        const upper = carPts.map((p, i) => (p && p.pess != null ? `${xPos(i).toFixed(1)},${yPos(p.pess).toFixed(1)}` : null)).filter(Boolean);
        const lower = carPts.map((p, i) => (p ? `${xPos(i).toFixed(1)},${yPos(p.total).toFixed(1)}` : null)).filter(Boolean).reverse();
        if (upper.length >= 2 && lower.length >= 2) {
          svg += `<polygon fill="rgba(225,29,72,0.13)" points="${[...upper, ...lower].join(' ')}" />`;
          svg += `<polyline fill="none" stroke="#e11d48" stroke-width="1.6" stroke-dasharray="3,4" opacity="0.65" points="${upper.join(' ')}" />`;
        }
      }
      const carPoly = carPts.map((p, i) => (p ? `${xPos(i).toFixed(1)},${yPos(p.total).toFixed(1)}` : null)).filter(Boolean);
      svg += `<polyline fill="none" stroke="#e11d48" stroke-width="2.6" stroke-dasharray="6,4" opacity="0.92" points="${carPoly.join(' ')}" />`;
      carPts.forEach((p, i) => {
        if (!p) return;
        const info = encodeURIComponent(JSON.stringify(p));
        svg += `<circle cx="${xPos(i)}" cy="${yPos(p.total)}" r="4" fill="#e11d48" stroke="var(--surface)" stroke-width="1.5" class="car-pt" data-ctip="${info}" style="cursor:pointer" />`;
      });
    }

    for (const s of series) {
      const isAct = s.idx === STATE.activeIdx;
      const poly = s.pts.map((p, i) => (p.mean !== null ? `${xPos(i).toFixed(1)},${yPos(p.mean).toFixed(1)}` : null)).filter(Boolean);
      const dash = s.isRail ? 'stroke-dasharray="7,4"' : '';
      svg += `<polyline fill="none" stroke="${s.color}" stroke-width="${isAct ? 3.2 : 2}" opacity="${isAct ? 1 : 0.55}" ${dash} points="${poly.join(' ')}" />`;
      s.pts.forEach((p, i) => {
        if (p.mean === null) return;
        const info = encodeURIComponent(JSON.stringify({ ...p, name: s.name }));
        svg += `<circle cx="${xPos(i)}" cy="${yPos(p.mean)}" r="${isAct ? 5 : 3.5}" fill="${s.color}" stroke="var(--surface)" stroke-width="1.5" class="h-pt" data-tip="${info}" style="cursor:pointer" />`;
      });
    }
    svg += `</svg>`;
    const el = $('hourlyChart');
    el.innerHTML = svg;
    el.querySelectorAll('.h-pt').forEach(node => {
      node.addEventListener('mousemove', e => {
        const d = JSON.parse(decodeURIComponent(node.dataset.tip));
        showTip(e, `<strong>${d.name} (${String(d.h).padStart(2, '0')}:00)</strong><br/>${t.meanLbl}: <b>${d.mean.toFixed(1)} ${t.minUnit}</b> • ${t.medLbl}: ${d.med.toFixed(1)}<br/>P25–P75: ${d.p25.toFixed(1)}–${d.p75.toFixed(1)}<br/>${t.p90Lbl}: <b>${d.p90.toFixed(1)} ${t.minUnit}</b> • N = ${d.n}`);
      });
      node.addEventListener('mouseleave', hideTip);
    });
    el.querySelectorAll('.car-pt').forEach(node => {
      node.addEventListener('mousemove', e => {
        const d = JSON.parse(decodeURIComponent(node.dataset.ctip));
        showTip(e, t.carTip(d.h, d.total.toFixed(1), d.pess != null ? d.pess.toFixed(1) : null, d.free.toFixed(1), d.delay.toFixed(1), d.km, d.park, d.prov));
      });
      node.addEventListener('mouseleave', hideTip);
    });
  }

  function renderSegmentsAndMap(it, filtered) {
    const t = T();
    let segLabels = [];
    if (it.transfers === 1) {
      segLabels = [
        `${t.trLeg1} (${it.legs[0].route_short_name})`,
        t.trWait,
        `${t.trLeg2} (${it.legs[1].route_short_name})`,
      ];
    } else {
      const segsMeta = it.legs[0].segments || [];
      segLabels = segsMeta.map(s => `${STATE.lang === 'en' ? s.from_name_en : s.from_name} ${dirArrow()} ${STATE.lang === 'en' ? s.to_name_en : s.to_name}`);
    }

    $('segLegend').innerHTML = segLabels.map((l, i) =>
      `<span class="legend-item"><span class="dot" style="background:${SEG_COLORS[i % SEG_COLORS.length]}"></span>${l}</span>`
    ).join('');

    const k = segLabels.length;
    const offPeak = it.trips.filter(tr => STATE.dows.has(tr.w) && tr.h >= 11 && tr.h <= 13 && tr.s && tr.s.length === k);
    const selSeg = filtered.filter(tr => tr.s && tr.s.length === k);
    const avgSegs = arr => segLabels.map((_, i) => (arr.length ? mean(arr.map(x => x.s[i])) : 0));
    const sSel = avgSegs(selSeg);
    const sOff = avgSegs(offPeak);

    if (it.dataSource === 'dedicated_track_gtfs') {
      $('segChart').innerHTML = `<div style="padding:22px;color:var(--purple);text-align:center;font-weight:700">${t.srcRail} (${it.legs[0].scheduled_min} ${t.minUnit})</div>`;
      $('segInsight').innerHTML = t.segInsightRail;
    } else if (it.dataSource === 'gtfs_fallback') {
      $('segChart').innerHTML = `<div style="padding:22px;color:var(--amber);text-align:center;font-weight:700">${t.srcFallback} (${it.legs[0].scheduled_min} ${t.minUnit})</div>`;
      $('segInsight').innerHTML = t.segInsightFallback;
    } else if (!k || !selSeg.length) {
      $('segChart').innerHTML = `<div style="padding:24px;color:var(--muted);text-align:center">${t.noData}</div>`;
      $('segInsight').textContent = '';
    } else {
      const rows = [
        { lbl: t.segRowSel, n: selSeg.length, vals: sSel, total: sSel.reduce((x, y) => x + y, 0) },
        { lbl: t.segRowOff, n: offPeak.length, vals: sOff, total: sOff.reduce((x, y) => x + y, 0) },
      ];
      const maxTot = Math.max(rows[0].total, rows[1].total, 15);
      const W = 560, H = 150, pad = { l: 96, r: 48, t: 16, b: 20 };
      const scale = v => (v / maxTot) * (W - pad.l - pad.r);
      let svg = `<svg viewBox="0 0 ${W} ${H}">`;
      rows.forEach((r, idx) => {
        const y = pad.t + idx * 56;
        svg += `<text x="${pad.l - 8}" y="${y + 20}" text-anchor="end" font-size="11.5" font-weight="700" fill="var(--text)">${r.lbl}</text>`;
        svg += `<text x="${pad.l - 8}" y="${y + 34}" text-anchor="end" font-size="10" fill="var(--muted)">n=${r.n}</text>`;
        let cx = pad.l;
        r.vals.forEach((v, si) => {
          const w = scale(v);
          const info = encodeURIComponent(JSON.stringify({ row: r.lbl, seg: segLabels[si], val: v }));
          svg += `<rect x="${cx}" y="${y + 6}" width="${Math.max(1, w)}" height="32" rx="3" fill="${SEG_COLORS[si % SEG_COLORS.length]}" class="seg-b" data-tip="${info}" style="cursor:pointer" />`;
          if (w > 28) svg += `<text x="${cx + w / 2}" y="${y + 26}" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">${v.toFixed(1)}</text>`;
          cx += w + 1.5;
        });
        svg += `<text x="${cx + 6}" y="${y + 26}" font-size="12" font-weight="800" fill="var(--text)">${r.total.toFixed(1)}${t.minShort}</text>`;
      });
      svg += `</svg>`;
      const el = $('segChart');
      el.innerHTML = svg;
      el.querySelectorAll('.seg-b').forEach(node => {
        node.addEventListener('mousemove', e => {
          const d = JSON.parse(decodeURIComponent(node.dataset.tip));
          showTip(e, `<strong>${d.seg}</strong><br/>${d.row}: <b>${d.val.toFixed(1)} ${t.minUnit}</b>`);
        });
        node.addEventListener('mouseleave', hideTip);
      });

      const diffs = sSel.map((v, i) => v - sOff[i]);
      const maxI = diffs.indexOf(Math.max(...diffs));
      $('segInsight').innerHTML = offPeak.length && diffs[maxI] > 0.6
        ? t.segInsightPeak(segLabels[maxI], sSel[maxI].toFixed(1), sOff[maxI].toFixed(1), diffs[maxI].toFixed(1))
        : t.segInsightSmooth;
    }

    renderRouteMap(it, sSel, sOff);
  }

  function makePinIcon(cls, text) {
    return L.divIcon({
      className: '',
      html: `<div class="map-pin-badge ${cls}">${text}</div>`,
      iconSize: [26, 26],
      iconAnchor: [13, 13],
      tooltipAnchor: [0, -14],
    });
  }

  function renderRouteMap(it, sSel, sOff) {
    const mapDiv = $('routeMap');
    if (typeof L === 'undefined') {
      mapDiv.innerHTML = '<div style="padding:40px;text-align:center;color:var(--muted)">Map unavailable offline</div>';
      return;
    }
    const t = T();
    if (!STATE.map) {
      STATE.map = L.map('routeMap', { zoomControl: true, attributionControl: false });
      L.tileLayer(cartoTileUrl(), { subdomains: 'abcd', maxZoom: 20 }).addTo(STATE.map);
      STATE.mapLayer = L.layerGroup().addTo(STATE.map);
    }
    STATE.mapLayer.clearLayers();
    const allPts = [];

    // 0. Optional Car Driving Route overlay
    const car = getEffectiveCarProfile(STATE.bundle && STATE.bundle.car_comparison, STATE.dows);
    const carBtn = $('btnToggleCarMap');
    if (carBtn) {
      if (car && car.route_coords && car.route_coords.length >= 2) {
        carBtn.classList.remove('hidden');
        carBtn.classList.toggle('active', STATE.showCarOnMap);
        carBtn.textContent = STATE.showCarOnMap ? t.btnCarMapHide : t.btnCarMapShow;
      } else {
        carBtn.classList.add('hidden');
      }
    }
    if (STATE.showCarOnMap && car && car.route_coords && car.route_coords.length >= 2) {
      const cw = getCarWindowStats(car, STATE.startMin, STATE.endMin);
      L.polyline(car.route_coords, { color: '#ffffff', weight: 6, opacity: 0.55 }).addTo(STATE.mapLayer);
      L.polyline(car.route_coords, { color: '#e11d48', weight: 4, dashArray: '8, 6', opacity: 0.9 })
        .bindTooltip(t.carMapTip(cw ? cw.totalMin.toFixed(1) : '—', car.distance_km)).addTo(STATE.mapLayer);
      car.route_coords.forEach(c => allPts.push(c));
    }

    // 1. Walking polylines (dashed slate with subtle white halo)
    const walkLegs = [
      { w: it.walkOrigin, lbl: t.walkToStopStep(it.raw.walk_origin_min || 0, it.walkOrigin ? it.walkOrigin.dist_m : 0) },
      { w: it.walkTransfer, lbl: it.walkTransfer ? `🚶 ${it.walkTransfer.dist_m}m` : '' },
      { w: it.walkDest, lbl: t.walkToDestStep(it.raw.walk_dest_min || 0, it.walkDest ? it.walkDest.dist_m : 0) },
    ];
    walkLegs.forEach(({ w, lbl }) => {
      if (w && w.coords && w.coords.length >= 2 && w.dist_m >= 15) {
        L.polyline(w.coords, { color: '#ffffff', weight: 6, opacity: 0.55 }).addTo(STATE.mapLayer);
        L.polyline(w.coords, { color: '#475569', weight: 3.5, dashArray: '6, 8', opacity: 0.95 })
          .bindTooltip(`🚶 ${lbl}`).addTo(STATE.mapLayer);
        w.coords.forEach(c => allPts.push(c));
      }
    });

    // 2. Transit legs (traffic-colored bus segments or purple rail/LRT)
    it.legs.forEach((leg, li) => {
      const stops = leg.route_map_stops || [];
      if (!stops.length) return;
      const fullCoords = stops.map(s => [s.lat, s.lon]);
      stops.forEach(s => allPts.push([s.lat, s.lon]));

      // Subtle dark casing underneath makes colored routes pop on light CARTO tiles
      L.polyline(fullCoords, { color: '#0f172a', weight: 8, opacity: 0.35 }).addTo(STATE.mapLayer);

      const cpIdx = stops.map((s, i) => (s.is_checkpoint ? i : -1)).filter(i => i >= 0);
      if (leg.mode !== 'bus') {
        L.polyline(fullCoords, { color: '#9333ea', weight: 5.5, opacity: 0.95 })
          .bindTooltip(`${modeIcon(leg.mode)} ${t.lineWord} ${leg.route_short_name} (${leg.agency_name})`).addTo(STATE.mapLayer);
      } else if (it.transfers === 0 && sSel.length && cpIdx.length >= 2) {
        const segsMeta = leg.segments || [];
        for (let k = 0; k < cpIdx.length - 1; k++) {
          const sl = stops.slice(cpIdx[k], cpIdx[k + 1] + 1);
          const selV = sSel[k] || 0;
          const offV = sOff[k] || 0;
          const delta = selV - offV;
          const ratio = offV > 0 ? delta / offV : 0;
          const col = ratio >= 0.45 || delta >= 3.5 ? '#ef4444' : (ratio >= 0.15 || delta >= 1.2 ? '#f59e0b' : '#22c55e');
          const segMeta = segsMeta[k];
          const segTitle = segMeta
            ? `${STATE.lang === 'en' ? segMeta.from_name_en : segMeta.from_name} ${dirArrow()} ${STATE.lang === 'en' ? segMeta.to_name_en : segMeta.to_name}`
            : `${t.lineWord} ${leg.route_short_name}`;
          const tipTxt = `<strong>${modeIcon(leg.mode)} ${t.lineWord} ${leg.route_short_name}</strong><br/>${segTitle}<br/>${t.segRowSel}: <b>${selV.toFixed(1)} ${t.minShort}</b>${offV > 0 ? ` • ${t.segRowOff}: ${offV.toFixed(1)} ${t.minShort}` : ''}`;
          L.polyline(sl.map(s => [s.lat, s.lon]), { color: col, weight: 5.5, opacity: 0.95 })
            .bindTooltip(tipTxt).addTo(STATE.mapLayer);
        }
      } else {
        const col = li === 0 ? '#0284c7' : '#ea580c';
        L.polyline(fullCoords, { color: col, weight: 5.5, opacity: 0.95 })
          .bindTooltip(`${modeIcon(leg.mode)} ${t.lineWord} ${leg.route_short_name} (${leg.agency_name})`).addTo(STATE.mapLayer);
      }

      // Stop dots (all stops subtle & hoverable; board/alight prominent)
      stops.forEach((s, i) => {
        const isEnd = i === 0 || i === stops.length - 1;
        const isCp = !!s.is_checkpoint;
        L.circleMarker([s.lat, s.lon], {
          radius: isEnd ? 6.5 : (isCp ? 4.5 : 3),
          fillColor: isEnd ? (leg.mode !== 'bus' ? '#9333ea' : '#0284c7') : '#ffffff',
          color: leg.mode !== 'bus' ? '#9333ea' : '#0f172a',
          weight: isEnd ? 2.5 : 1.5,
          fillOpacity: 1,
        }).bindTooltip(`${STATE.lang === 'en' ? s.name_en : s.name} (#${s.code})`).addTo(STATE.mapLayer);
      });
    });

    // 3. Origin, Destination & Transfer Hub pins
    const origObj = STATE.bundle && STATE.bundle.origin;
    const destObj = STATE.bundle && STATE.bundle.dest;
    if (origObj && origObj.lat) {
      allPts.push([origObj.lat, origObj.lon]);
      L.marker([origObj.lat, origObj.lon], { icon: makePinIcon('map-pin-orig', 'A'), zIndexOffset: 500 })
        .bindTooltip(`📍 ${origObj.label || stopLabel(origObj)}`).addTo(STATE.mapLayer);
    }
    if (destObj && destObj.lat) {
      allPts.push([destObj.lat, destObj.lon]);
      L.marker([destObj.lat, destObj.lon], { icon: makePinIcon('map-pin-dest', 'B'), zIndexOffset: 500 })
        .bindTooltip(`🏁 ${destObj.label || stopLabel(destObj)}`).addTo(STATE.mapLayer);
    }
    if (it.transfers === 1) {
      const hub = it.legs[0].alight_stop;
      L.marker([hub.lat, hub.lon], { icon: makePinIcon('map-pin-hub', '⇄'), zIndexOffset: 450 })
        .bindTooltip(`🔄 ${stopLabel(hub)} (#${hub.stop_code})`).addTo(STATE.mapLayer);
    }

    if (allPts.length) {
      const bounds = L.latLngBounds(allPts);
      const fit = () => {
        if (!STATE.map) return;
        STATE.map.invalidateSize(false);
        STATE.map.fitBounds(bounds, { padding: [30, 30], maxZoom: 16, animate: false });
      };
      fit();
      requestAnimationFrame(fit);
      setTimeout(fit, 180);
    }
  }

  function renderHalfHourChart(it) {
    const t = T();
    const isAllDay = STATE.startMin === 0 && STATE.endMin >= 23 * 60;
    const center = isAllDay ? 8 * 60 : Math.floor((STATE.startMin + STATE.endMin) / 2);
    const startH = Math.max(6 * 60, Math.floor((center - 120) / 30) * 30);
    const bins = [];
    for (let s = startH; s < Math.min(22 * 60, startH + 270); s += 30) {
      const vals = it.trips.filter(tr => STATE.dows.has(tr.w) && (tr.h * 60 + tr.m) >= s && (tr.h * 60 + tr.m) < s + 30).map(x => x.dur);
      bins.push({ lbl: fmtMin(s), endLbl: fmtMin(s + 30), n: vals.length, mean: vals.length ? mean(vals) : 0, med: vals.length ? pct(vals, 50) : 0, p90: vals.length ? pct(vals, 90) : 0 });
    }
    const yMax = Math.max(30, ...bins.map(b => Math.ceil((b.p90 + 4) / 5) * 5));
    const W = 560, H = 250, pad = { l: 42, r: 16, t: 22, b: 40 };
    const bw = (W - pad.l - pad.r) / Math.max(1, bins.length);
    const yPos = v => pad.t + ((yMax - v) / yMax) * (H - pad.t - pad.b);

    let svg = `<svg viewBox="0 0 ${W} ${H}">`;
    const step = yMax > 45 ? 10 : 5;
    for (let y = step; y <= yMax; y += step) {
      const yp = yPos(y);
      svg += `<line x1="${pad.l}" y1="${yp}" x2="${W - pad.r}" y2="${yp}" stroke="var(--border)" stroke-dasharray="3,4" />`;
      svg += `<text x="${pad.l - 6}" y="${yp + 4}" text-anchor="end" font-size="10.5" fill="var(--muted)">${y}${t.minShort}</text>`;
    }
    bins.forEach((b, i) => {
      const x = pad.l + i * bw + bw * 0.18, w = bw * 0.64, cx = x + w / 2;
      const yM = yPos(b.mean), yB = yPos(0), yP = yPos(Math.min(yMax, b.p90));
      const ratio = it.schedMin > 0 ? b.mean / it.schedMin : 1;
      const col = ratio >= 1.5 ? 'var(--red)' : (ratio >= 1.25 ? 'var(--accent-2)' : (ratio >= 1.1 ? 'var(--amber)' : 'var(--green)'));
      const info = encodeURIComponent(JSON.stringify(b));
      svg += `<rect x="${x}" y="${yM}" width="${w}" height="${Math.max(0, yB - yM)}" rx="5" fill="${col}" opacity="0.88" class="b-bar" data-tip="${info}" style="cursor:pointer" />`;
      if (b.n > 0) {
        svg += `<line x1="${cx}" y1="${yM}" x2="${cx}" y2="${yP}" stroke="var(--text)" stroke-width="1.5" opacity="0.7" />`;
        svg += `<line x1="${cx - 5}" y1="${yP}" x2="${cx + 5}" y2="${yP}" stroke="var(--text)" stroke-width="1.5" opacity="0.7" />`;
        svg += `<text x="${cx}" y="${yM - 5}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--text)">${b.mean.toFixed(1)}</text>`;
      }
      svg += `<text x="${cx}" y="${H - 18}" text-anchor="middle" font-size="10" fill="var(--muted)">${b.lbl}</text>`;
      svg += `<text x="${cx}" y="${H - 6}" text-anchor="middle" font-size="9" fill="var(--muted)">n=${b.n}</text>`;
    });
    svg += `</svg>`;
    const el = $('halfChart');
    el.innerHTML = svg;
    el.querySelectorAll('.b-bar').forEach(node => {
      node.addEventListener('mousemove', e => {
        const d = JSON.parse(decodeURIComponent(node.dataset.tip));
        showTip(e, `<strong>${d.lbl}–${d.endLbl}</strong><br/>${t.meanLbl}: <b>${d.mean.toFixed(1)} ${t.minUnit}</b><br/>${t.medLbl}: ${d.med.toFixed(1)} ${t.minUnit}<br/>${t.p90Lbl}: <b>${d.p90.toFixed(1)} ${t.minUnit}</b><br/>${t.tripsLbl}: ${d.n}`);
      });
      node.addEventListener('mouseleave', hideTip);
    });
  }

  function renderHistogram(filtered) {
    const t = T(), durs = filtered.map(x => x.dur), el = $('histChart');
    if (!durs.length) { el.innerHTML = `<div style="padding:40px;color:var(--muted);text-align:center">${t.noData}</div>`; return; }

    const minB = Math.floor(Math.min(...durs) / 2) * 2;
    const maxB = Math.ceil(Math.max(...durs) / 2) * 2 + 2;
    const buckets = [];
    for (let b = minB; b < maxB; b += 2) buckets.push({ lo: b, hi: b + 2, count: durs.filter(v => v >= b && v < b + 2).length });
    const maxC = Math.max(...buckets.map(b => b.count), 1);
    const W = 560, H = 250, pad = { l: 36, r: 16, t: 22, b: 34 };
    const bw = (W - pad.l - pad.r) / Math.max(1, buckets.length);
    const yPos = c => pad.t + ((maxC - c) / maxC) * (H - pad.t - pad.b);

    let svg = `<svg viewBox="0 0 ${W} ${H}">`;
    buckets.forEach((b, i) => {
      const x = pad.l + i * bw + 1.5, w = Math.max(4, bw - 3), y = yPos(b.count);
      const info = encodeURIComponent(JSON.stringify(b));
      svg += `<rect x="${x}" y="${y}" width="${w}" height="${yPos(0) - y}" rx="3" fill="var(--accent)" opacity="0.82" class="hist-b" data-tip="${info}" style="cursor:pointer" />`;
      if (i % Math.max(1, Math.ceil(buckets.length / 9)) === 0) {
        svg += `<text x="${x + w / 2}" y="${H - 12}" text-anchor="middle" font-size="10.5" fill="var(--muted)">${b.lo}${t.minShort}</text>`;
      }
    });
    const mVal = mean(durs), p90Val = pct(durs, 90);
    const xVal = v => pad.l + ((v - minB) / Math.max(2, maxB - minB)) * (W - pad.l - pad.r);
    svg += `<line x1="${xVal(mVal)}" y1="${pad.t}" x2="${xVal(mVal)}" y2="${H - pad.b}" stroke="var(--text)" stroke-width="2" stroke-dasharray="4,3" />`;
    svg += `<line x1="${xVal(p90Val)}" y1="${pad.t}" x2="${xVal(p90Val)}" y2="${H - pad.b}" stroke="var(--accent-2)" stroke-width="2" stroke-dasharray="4,3" />`;
    svg += `</svg>`;
    el.innerHTML = svg;
    el.querySelectorAll('.hist-b').forEach(node => {
      node.addEventListener('mousemove', e => {
        const d = JSON.parse(decodeURIComponent(node.dataset.tip));
        showTip(e, `<strong>${d.lo}–${d.hi} ${t.minUnit}</strong><br/>${t.tripsLbl}: <b>${d.count}</b> (${((d.count / durs.length) * 100).toFixed(1)}%)`);
      });
      node.addEventListener('mouseleave', hideTip);
    });
  }

  function renderDowChart(it) {
    const t = T();
    const days = getBundleAvailableDows(STATE.bundle);
    const rows = days.map(w => {
      const vals = it.trips.filter(tr => tr.w === w && (tr.h * 60 + tr.m) >= STATE.startMin && (tr.h * 60 + tr.m) <= STATE.endMin).map(x => x.dur);
      return { w, lbl: t.dowShort[w], full: t.dowFull[w], n: vals.length, mean: vals.length ? mean(vals) : 0, med: vals.length ? pct(vals, 50) : 0, p90: vals.length ? pct(vals, 90) : 0 };
    });
    const yMax = Math.max(30, ...rows.map(r => Math.ceil((r.p90 + 4) / 5) * 5));
    const W = 560, H = 240, pad = { l: 42, r: 16, t: 22, b: 38 };
    const bw = (W - pad.l - pad.r) / Math.max(1, days.length);
    const yPos = v => pad.t + ((yMax - v) / yMax) * (H - pad.t - pad.b);

    let svg = `<svg viewBox="0 0 ${W} ${H}">`;
    const step = yMax > 45 ? 10 : 5;
    for (let y = step; y <= yMax; y += step) {
      const yp = yPos(y);
      svg += `<line x1="${pad.l}" y1="${yp}" x2="${W - pad.r}" y2="${yp}" stroke="var(--border)" stroke-dasharray="3,4" />`;
      svg += `<text x="${pad.l - 6}" y="${yp + 4}" text-anchor="end" font-size="10.5" fill="var(--muted)">${y}${t.minShort}</text>`;
    }
    rows.forEach((r, i) => {
      const x = pad.l + i * bw + bw * 0.22, w = bw * 0.56, cx = x + w / 2;
      const act = STATE.dows.has(r.w);
      const yM = yPos(r.mean), yB = yPos(0), yP = yPos(Math.min(yMax, r.p90)), yMed = yPos(r.med);
      const info = encodeURIComponent(JSON.stringify(r));
      svg += `<g class="d-bar-group" data-dow="${r.w}" data-tip="${info}" style="cursor:pointer">`;
      svg += `<rect x="${x}" y="${pad.t}" width="${w}" height="${H - pad.t - pad.b}" fill="transparent" />`;
      svg += `<rect x="${x}" y="${yM}" width="${w}" height="${Math.max(0, yB - yM)}" rx="6" fill="var(--purple)" opacity="${act ? 0.85 : 0.22}" />`;
      if (r.n > 0) {
        svg += `<line x1="${cx}" y1="${yM}" x2="${cx}" y2="${yP}" stroke="var(--text)" stroke-width="1.5" opacity="${act ? 0.8 : 0.25}" />`;
        svg += `<line x1="${cx - 6}" y1="${yP}" x2="${cx + 6}" y2="${yP}" stroke="var(--text)" stroke-width="1.5" opacity="${act ? 0.8 : 0.25}" />`;
        svg += `<circle cx="${cx}" cy="${yMed}" r="3.8" fill="#fff" stroke="var(--surface)" stroke-width="1.5" />`;
        svg += `<text x="${cx}" y="${yM - 5}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--text)" opacity="${act ? 1 : 0.45}">${r.mean.toFixed(1)}</text>`;
      }
      svg += `<text x="${cx}" y="${H - 18}" text-anchor="middle" font-size="11.5" font-weight="700" fill="${act ? 'var(--accent)' : 'var(--muted)'}">${r.lbl}</text>`;
      svg += `<text x="${cx}" y="${H - 5}" text-anchor="middle" font-size="9.5" fill="var(--muted)">n=${r.n}</text>`;
      svg += `</g>`;
    });
    svg += `</svg>`;
    const el = $('dowChart');
    el.innerHTML = svg;
    el.querySelectorAll('.d-bar-group').forEach(node => {
      node.addEventListener('mousemove', e => {
        const d = JSON.parse(decodeURIComponent(node.dataset.tip));
        showTip(e, `<strong>${d.full}</strong><br/>${t.meanLbl}: <b>${d.mean.toFixed(1)} ${t.minUnit}</b><br/>${t.medLbl}: ${d.med.toFixed(1)} ${t.minUnit}<br/>${t.p90Lbl}: <b>${d.p90.toFixed(1)} ${t.minUnit}</b><br/>${t.tripsLbl}: ${d.n}<br/><span style="color:#94a3b8">${t.dowTipHint}</span>`);
      });
      node.addEventListener('mouseleave', hideTip);
    });
  }

  function renderSchedule(it) {
    const t = T();
    const leg0 = it.legs[0];
    const isFriOnly = isFridayOnlyFilter(STATE.dows) && Array.isArray(leg0.schedule_board_times_friday) && leg0.schedule_board_times_friday.length > 0;
    const times = getActiveBoardTimes(leg0, STATE.dows);
    $('schedAllLbl').textContent = isFriOnly ? t.schedAllLblFri : t.schedAllLbl;
    const slotMins = times.map(hhmm => ({
      hhmm,
      min: parseInt(hhmm.slice(0, 2)) * 60 + parseInt(hhmm.slice(3, 5)),
      samples: [],
    }));

    // Match real GPS boarding times to their nearest scheduled departure slot (within -6m .. +22m)
    if (leg0.data_source === 'siri_gps' && slotMins.length) {
      const seenDaySlot = new Set();
      for (const tr of it.trips || []) {
        if (!STATE.dows.has(tr.w)) continue;
        const bm = tr.h * 60 + tr.m;
        let bestSlot = null, bestAbs = 999, bestDiff = 0;
        for (const sl of slotMins) {
          const diff = bm - sl.min;
          if (diff >= -6 && diff <= 22 && Math.abs(diff) < bestAbs) {
            bestAbs = Math.abs(diff);
            bestDiff = diff;
            bestSlot = sl;
          }
        }
        if (bestSlot) {
          const key = `${tr.d}:${bestSlot.hhmm}`;
          if (!seenDaySlot.has(key)) {
            seenDaySlot.add(key);
            bestSlot.samples.push({ d: tr.d, w: tr.w, actMin: bm, hhmm: tr.o, delay: bestDiff });
          }
        }
      }
    }

    const fmtChip = (sl, isRush) => {
      if (!sl.samples.length) {
        return `<span class="chip ${isRush ? 'rush' : ''}">${sl.hhmm}</span>`;
      }
      const actMins = sl.samples.map(s => s.actMin);
      const medMin = Math.round(pct(actMins, 50));
      const p90Min = Math.round(pct(actMins, 90));
      const medDelay = Math.round(pct(sl.samples.map(s => s.delay), 50));
      const medStr = fmtMin(medMin);
      const p90Str = fmtMin(p90Min);
      const cls = medDelay <= 2 ? 'on-time' : (medDelay <= 6 ? 'late-med' : 'late-bad');
      const recent = [...sl.samples]
        .sort((a, b) => b.d.localeCompare(a.d))
        .slice(0, 6)
        .map(s => `<span class="ltr">${s.d.slice(5)} (${t.dowShort[s.w] || s.w}): <b>${s.hhmm}</b> (${s.delay >= 0 ? '+' : ''}${s.delay}m)</span>`);
      const tipHtml = encodeURIComponent(t.schedTip(sl.hhmm, medStr, medDelay, p90Str, sl.samples.length, recent));
      return `<span class="chip has-actual ${isRush ? 'rush' : ''}" data-stip="${tipHtml}">
        <span class="chip-plan">${sl.hhmm}</span>
        <span style="opacity:0.5">→</span>
        <span class="chip-act ${cls}">~${medStr}</span>
      </span>`;
    };

    const inWin = slotMins.filter(sl => sl.min >= STATE.startMin && sl.min <= STATE.endMin);
    $('schedNote').textContent = `${modeIcon(leg0.mode)} ${leg0.route_short_name} @ ${stopLabel(leg0.board_stop)} (#${leg0.board_stop.stop_code})`;
    $('schedWinChips').innerHTML = inWin.length
      ? inWin.map(sl => fmtChip(sl, true)).join('')
      : '<span class="card-note">—</span>';
    $('schedAllChips').innerHTML = slotMins.map(sl => fmtChip(sl, sl.min >= STATE.startMin && sl.min <= STATE.endMin)).join('');

    [$('schedWinChips'), $('schedAllChips')].forEach(box => {
      box.querySelectorAll('[data-stip]').forEach(el => {
        el.addEventListener('mousemove', e => showTip(e, decodeURIComponent(el.dataset.stip)));
        el.addEventListener('mouseleave', hideTip);
      });
    });
  }

  function renderTable(it, filtered) {
    const t = T();
    $('tableTitle').textContent = t.tableTitle(filtered.length);
    const sorted = [...filtered].sort((x, y) => {
      const xv = x[STATE.sortKey], yv = y[STATE.sortKey];
      const cmp = typeof xv === 'number' ? xv - yv : String(xv).localeCompare(String(yv));
      return STATE.sortAsc ? cmp : -cmp;
    });
    const visible = SNAP ? sorted : sorted.slice(0, 250);
    const chevron = STATE.lang === 'he' ? '‹' : '›';
    const tbody = $('tripTableBody');
    tbody.innerHTML = visible.map((tr, idx) => {
      const ratio = it.schedMin > 0 ? tr.dur / it.schedMin : 1;
      const cls = ratio < 1.2 ? 'tag-fast' : (ratio < 1.55 ? 'tag-med' : 'tag-slow');
      const diff = tr.dur - it.schedMin;
      const segStr = tr.s ? tr.s.map(v => v.toFixed(1)).join(' | ') : (tr.ride_min ? `${tr.ride_min}m ride` : '—');
      return `<tr class="trip-row" tabindex="0" data-tidx="${idx}">
        <td><span class="ltr">${tr.d}</span></td>
        <td>${t.dowFull[tr.w] || tr.w}</td>
        <td><span class="ltr">${tr.o}</span></td>
        <td><span class="ltr">${tr.a}</span></td>
        <td><span class="tag ${cls}"><span class="ltr">${tr.dur.toFixed(1)}</span> ${t.minUnit}</span></td>
        <td style="color:${diff > 10 ? 'var(--red)' : 'var(--muted)'}"><span class="ltr">${diff >= 0 ? '+' : ''}${diff.toFixed(1)}</span> ${t.minShort}</td>
        <td style="font-family:ui-monospace,monospace;font-size:12px;color:var(--muted)"><span class="ltr">${segStr}</span><span class="row-open-hint" aria-hidden="true">${chevron}</span></td>
      </tr>`;
    }).join('') || `<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:18px">${t.noData}</td></tr>`;

    tbody.querySelectorAll('tr.trip-row').forEach(row => {
      const open = () => {
        const idx = parseInt(row.dataset.tidx, 10);
        if (!Number.isNaN(idx) && visible[idx]) openTripModal(it, visible[idx], filtered);
      };
      row.addEventListener('click', open);
      row.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); }
      });
    });
  }

  function parseHHMM(s) {
    if (!s || typeof s !== 'string' || !s.includes(':')) return null;
    const [hh, mm] = s.split(':').map(n => parseInt(n, 10));
    if (Number.isNaN(hh) || Number.isNaN(mm)) return null;
    return hh * 60 + mm;
  }

  function fmtClockMin(m) {
    const wrapped = ((Math.round(m) % 1440) + 1440) % 1440;
    return fmtMin(wrapped);
  }

  function closeTripModal() {
    STATE.modalOpenSeq = (STATE.modalOpenSeq || 0) + 1;
    $('tripModalBackdrop').classList.add('hidden');
    document.body.style.overflow = '';
  }

  function openTripModal(it, tr, filtered) {
    const t = T();
    const arr = dirArrow();
    const seq = (STATE.modalOpenSeq || 0) + 1;
    STATE.modalOpenSeq = seq;

    const durs = filtered.map(x => x.dur);
    const winMed = durs.length ? pct(durs, 50) : tr.dur;
    const slowerCount = durs.filter(v => v > tr.dur + 0.05).length;
    const fasterPct = durs.length > 1 ? Math.round((slowerCount / durs.length) * 100) : 50;
    const diffMed = tr.dur - winMed;
    const diffSched = tr.dur - it.schedMin;

    const durColor = diffMed <= 0 ? 'var(--green)' : (diffMed <= 4 ? 'var(--amber)' : 'var(--red)');
    const schedColor = diffSched <= 3 ? 'var(--green)' : (diffSched <= 10 ? 'var(--amber)' : 'var(--red)');

    const legBadges = it.legs.map((l, idx) =>
      `<span class="line-num-badge" style="font-size:13px;padding:2px 8px;background:${l.mode !== 'bus' ? 'var(--purple)' : LINE_COLORS[idx % LINE_COLORS.length]}">${modeIcon(l.mode)} ${l.route_short_name}</span>`
    ).join(` <span style="color:var(--muted)">${arr}</span> `);

    $('modalTitle').innerHTML = `${legBadges} <span style="margin-inline-start:6px">${t.modalTitle(it.label, tr.d)}</span>`;
    $('modalSubtitle').innerHTML = `${t.modalSub(t.dowFull[tr.w] || tr.w, `<span class="ltr">${tr.o}</span>`, `<span class="ltr">${tr.a}</span>`)} • ${srcBadgeHtml(it.dataSource)}`;

    // 1. Summary KPIs
    let breakText = '';
    if (it.isAddr && it.transfers === 1) {
      breakText = t.mBreakTrans((tr.ride_min ?? 0).toFixed(1), (tr.transfer_wait_min ?? 0).toFixed(1), (it.totalWalkMin || 0).toFixed(1));
    } else if (it.isAddr) {
      breakText = t.mBreakDirect((tr.ride_min ?? tr.dur).toFixed(1), (it.totalWalkMin || 0).toFixed(1), (it.initWaitMin || 0).toFixed(1));
    } else {
      breakText = t.mBreakStop(tr.dur.toFixed(1), (it.schedMin || 0).toFixed(1));
    }

    const kpisHtml = `
      <div class="modal-kpis">
        <div class="modal-kpi">
          <div class="lbl">${t.mKpiTotal}</div>
          <div class="val" style="color:var(--accent)"><span class="ltr">${tr.dur.toFixed(1)}</span> <span style="font-size:13px">${t.minUnit}</span></div>
          <div class="sub">${t.mKpiFasterThan(fasterPct)}</div>
        </div>
        <div class="modal-kpi">
          <div class="lbl">${t.mKpiVsMed}</div>
          <div class="val" style="color:${durColor}"><span class="ltr">${diffMed >= 0 ? '+' : ''}${diffMed.toFixed(1)}</span> <span style="font-size:13px">${t.minUnit}</span></div>
          <div class="sub">${t.mKpiMedSub(winMed.toFixed(1))}</div>
        </div>
        <div class="modal-kpi">
          <div class="lbl">${t.mKpiVsSched}</div>
          <div class="val" style="color:${schedColor}"><span class="ltr">${diffSched >= 0 ? '+' : ''}${diffSched.toFixed(1)}</span> <span style="font-size:13px">${t.minUnit}</span></div>
          <div class="sub">${t.mKpiSchedSub((it.schedMin || 0).toFixed(1))}</div>
        </div>
        <div class="modal-kpi">
          <div class="lbl">${t.mKpiBreak}</div>
          <div class="val" style="font-size:14px;line-height:1.35;margin-top:6px">${breakText}</div>
          <div class="sub">${it.isAddr && it.timedExit ? t.mWaitTimedSub : (it.isAddr ? `${t.walkShort}: ${it.totalWalkM || 0}m` : `${t.lineWord} ${it.legs[0].route_short_name}`)}</div>
        </div>
      </div>
    `;

    // 2. Chronological Door-to-Door Timeline
    const boardMin = tr.h * 60 + tr.m;
    const alightMin = parseHHMM(tr.a) ?? (boardMin + (tr.ride_min ?? tr.dur));
    const walkOrigMin = it.isAddr ? (it.raw.walk_origin_min || 0) : 0;
    const walkOrigDist = it.isAddr && it.raw.walk_origin ? (it.raw.walk_origin.dist_m || 0) : 0;
    const walkDestMin = it.isAddr ? (it.raw.walk_dest_min || 0) : 0;
    const walkDestDist = it.isAddr && it.raw.walk_dest ? (it.raw.walk_dest.dist_m || 0) : 0;
    const initWaitMin = it.isAddr ? (it.initWaitMin || 0) : 0;
    const reachStopMin = boardMin - initWaitMin;
    const leaveOrigMin = reachStopMin - walkOrigMin;
    const arriveDestMin = alightMin + walkDestMin;

    const tlItems = [];
    const origName = (STATE.bundle && STATE.bundle.origin && STATE.bundle.origin.label)
      || (STATE.originPlace && STATE.originPlace.label) || stopLabel(it.legs[0].board_stop);
    const destName = (STATE.bundle && STATE.bundle.dest && STATE.bundle.dest.label)
      || (STATE.destPlace && STATE.destPlace.label) || stopLabel(it.legs[it.legs.length - 1].alight_stop);

    if (it.isAddr && walkOrigMin > 0) {
      tlItems.push({
        time: fmtClockMin(leaveOrigMin),
        dot: 'walk',
        dashed: true,
        title: `🚶 ${t.mLeaveOrig}: ${origName}`,
        sub: t.mWalkToStop(walkOrigDist, `${stopLabel(it.legs[0].board_stop)} (#${it.legs[0].board_stop.stop_code})`),
        dur: `${walkOrigMin.toFixed(1)} ${t.minShort}`,
      });
    }

    if (it.isAddr && initWaitMin > 0) {
      const wd = it.waitDetails || {};
      let wSub = t.mWaitSchedSub(wd.scheduled_headway_min);
      if (it.timedExit) wSub = t.mWaitTimedSub;
      else if (wd.source === 'siri_gps_median' && wd.actual_gap_median_min) wSub = t.mWaitGpsSub(wd.actual_gap_median_min);
      tlItems.push({
        time: fmtClockMin(reachStopMin),
        dot: 'wait',
        dashed: false,
        title: `⏳ ${t.mWaitStop} — ${stopLabel(it.legs[0].board_stop)}`,
        sub: wSub,
        dur: `${initWaitMin.toFixed(1)} ${t.minShort}`,
      });
    }

    it.legs.forEach((leg, i) => {
      const legStart = i === 0 ? tr.o : (tr.leg2_dep || tr.o);
      const legEnd = (i === 0 && it.transfers === 1) ? (tr.leg1_arr || '—') : tr.a;
      const legDur = it.transfers === 1
        ? (i === 0 ? tr.ride1_min : tr.ride2_min)
        : (tr.ride_min ?? tr.dur);
      tlItems.push({
        time: legStart,
        dot: leg.mode === 'bus' ? 'bus' : 'rail',
        dashed: false,
        title: `${modeIcon(leg.mode)} ${t.lineWord} ${leg.route_short_name} (${leg.agency_name})`,
        sub: `${t.mBoardAt(stopLabel(leg.board_stop), leg.board_stop.stop_code)} ${arr} ${t.mAlightAt(stopLabel(leg.alight_stop), leg.alight_stop.stop_code)} (<span class="ltr">${legStart}–${legEnd}</span>)`,
        dur: legDur != null ? `${Number(legDur).toFixed(1)} ${t.minShort}` : '—',
      });

      if (i === 0 && it.transfers === 1) {
        const hub = it.transferStats
          ? (STATE.lang === 'en' ? it.transferStats.hub_name_en : it.transferStats.hub_name)
          : stopLabel(leg.alight_stop);
        const twDist = it.walkTransfer ? (it.walkTransfer.dist_m || 0) : (it.raw.transfer_walk_m || 0);
        tlItems.push({
          time: tr.leg1_arr || '—',
          dot: 'transfer',
          dashed: twDist > 20,
          title: `🔄 ${t.mTransferAt(hub)}`,
          sub: t.mTransferSub(tr.leg1_arr || '—', tr.leg2_dep || '—', twDist),
          dur: tr.transfer_wait_min != null ? `${Number(tr.transfer_wait_min).toFixed(1)} ${t.minShort}` : '—',
        });
      }
    });

    if (it.isAddr && walkDestMin > 0) {
      tlItems.push({
        time: tr.a,
        dot: 'walk',
        dashed: true,
        title: `🚶 ${t.mWalkToDest(walkDestDist, destName)}`,
        sub: `${t.mAlightAt(stopLabel(it.legs[it.legs.length - 1].alight_stop), it.legs[it.legs.length - 1].alight_stop.stop_code)}`,
        dur: `${walkDestMin.toFixed(1)} ${t.minShort}`,
      });
    }

    tlItems.push({
      time: it.isAddr ? fmtClockMin(arriveDestMin) : tr.a,
      dot: 'dest',
      dashed: false,
      isLast: true,
      title: `🏁 ${t.mArriveDest}: ${destName}`,
      sub: it.isAddr ? `${t.mKpiTotal}: ${tr.dur.toFixed(1)} ${t.minUnit}` : `${stopLabel(it.legs[0].alight_stop)} (#${it.legs[0].alight_stop.stop_code})`,
      dur: '',
    });

    const timelineHtml = `
      <div>
        <div class="modal-section-title">${t.mTimelineTitle}</div>
        <div class="v-timeline">
          ${tlItems.map(step => `
            <div class="vt-item">
              <div class="vt-time">${step.time}</div>
              <div class="vt-rail">
                <div class="vt-dot ${step.dot}"></div>
                ${step.isLast ? '' : `<div class="vt-line ${step.dashed ? 'dashed' : ''}"></div>`}
              </div>
              <div class="vt-main">
                <div><strong>${step.title}</strong></div>
                ${step.sub ? `<div class="vt-sub">${step.sub}</div>` : ''}
              </div>
              ${step.dur ? `<div class="vt-dur"><span class="ltr">${step.dur}</span></div>` : '<div></div>'}
            </div>
          `).join('')}
        </div>
      </div>
    `;

    // 3. Sub-Segment Comparison (This Trip vs. Window Avg)
    let segCmpHtml = '';
    let segLabels = null;
    if (tr.s && tr.s.length) {
      if (it.transfers === 1 && tr.s.length === 3) {
        segLabels = [
          `${t.trLeg1} (${it.legs[0].route_short_name})`,
          t.trWait,
          `${t.trLeg2} (${it.legs[1].route_short_name})`,
        ];
      } else if (it.legs[0].segments && it.legs[0].segments.length === tr.s.length) {
        segLabels = it.legs[0].segments.map(s =>
          `${STATE.lang === 'en' ? s.from_name_en : s.from_name} ${arr} ${STATE.lang === 'en' ? s.to_name_en : s.to_name}`
        );
      }
    }
    if (segLabels) {
      const segAvgs = segLabels.map((_, idx) => {
        const vals = filtered.filter(x => x.s && x.s[idx] != null).map(x => x.s[idx]);
        return vals.length ? mean(vals) : tr.s[idx];
      });
      const maxSeg = Math.max(1, ...tr.s, ...segAvgs);
      const rowsHtml = segLabels.map((lbl, idx) => {
        const val = tr.s[idx];
        const avgV = segAvgs[idx];
        const delta = val - avgV;
        const pctW = Math.min(100, Math.round((val / maxSeg) * 100));
        const col = delta > 1.5 ? 'var(--red)' : (delta > 0.5 ? 'var(--amber)' : 'var(--green)');
        return `
          <div class="seg-cmp-row">
            <div style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis" title="${lbl}">${lbl}</div>
            <div class="seg-cmp-bar-bg">
              <div class="seg-cmp-bar-fill" style="width:${pctW}%;background:${col}"></div>
            </div>
            <div style="text-align:end;font-size:12px">
              <strong style="color:${col}"><span class="ltr">${val.toFixed(1)}</span> ${t.minShort}</strong>
              <span style="color:var(--muted)"> (${t.mSegAvgLbl(avgV.toFixed(1))})</span>
            </div>
          </div>
        `;
      }).join('');
      segCmpHtml = `
        <div>
          <div class="modal-section-title">${t.mSegCmpTitle}</div>
          ${rowsHtml}
        </div>
      `;
    }

    // 4. Stop-by-Stop GPS Progression containers (one per leg)
    const rideIds = Array.isArray(tr.ride_ids)
      ? tr.ride_ids
      : (typeof tr.id === 'number' ? [tr.id] : []);

    const stopsContainersHtml = it.legs.map((leg, i) => `
      <div id="modalLegStops_${i}">
        <div class="modal-section-title">
          <span>${modeIcon(leg.mode)} ${t.mStopsTitle(leg.route_short_name, leg.agency_name)}</span>
          <span class="card-note" id="modalLegVeh_${i}"></span>
        </div>
        <div class="card-note" id="modalLegStopsBody_${i}" style="padding:10px 0">
          ${leg.data_source === 'dedicated_track_gtfs' ? t.mStopsRailNote : (leg.data_source === 'gtfs_fallback' ? t.mStopsFallbackNote : (typeof rideIds[i] === 'number' ? t.mStopsLoading : t.mStopsUnavailable))}
        </div>
      </div>
    `).join('');

    $('modalBody').innerHTML = kpisHtml + timelineHtml + segCmpHtml + stopsContainersHtml;
    $('tripModalBackdrop').classList.remove('hidden');
    document.body.style.overflow = 'hidden';

    // Async fetch stop-by-stop GPS crossings for each SIRI leg
    it.legs.forEach((leg, i) => {
      const rid = rideIds[i];
      if (leg.data_source === 'dedicated_track_gtfs' || typeof rid !== 'number') return;
      if (leg.line_ref == null || leg.board_seq == null || leg.alight_seq == null) return;

      const url = `/api/rides/${rid}/stops?line_ref=${leg.line_ref}&board_seq=${leg.board_seq}&alight_seq=${leg.alight_seq}`;
      apiJson(url).then(data => {
        if (STATE.modalOpenSeq !== seq) return;
        const vehEl = $(`modalLegVeh_${i}`);
        const bodyEl = $(`modalLegStopsBody_${i}`);
        if (!bodyEl) return;
        if (vehEl && data.vehicle_ref) vehEl.textContent = t.mVehicleBadge(data.vehicle_ref);

        const stops = data.stops || [];
        if (!stops.length) {
          bodyEl.textContent = t.mStopsUnavailable;
          return;
        }
        const validSteps = stops.map(s => s.step_min).filter(v => v != null && v > 0);
        const avgStep = validSteps.length ? mean(validSteps) : 1.5;

        const rows = stops.map(st => {
          const sName = STATE.lang === 'en' ? (st.stop_name_en || st.stop_name) : st.stop_name;
          let stepCls = '';
          if (st.step_min != null) {
            if (st.step_min >= Math.max(3.5, avgStep * 2.2)) stepCls = 'hot-step';
            else if (st.step_min >= Math.max(2.2, avgStep * 1.5)) stepCls = 'warm-step';
          }
          const del = st.delay_vs_sched_min;
          const delCol = del == null ? 'var(--muted)' : (del > 5 ? 'var(--red)' : (del > 2 ? 'var(--amber)' : 'var(--green)'));
          return `
            <tr>
              <td style="color:var(--muted)"><span class="ltr">${st.seq}</span></td>
              <td>
                <strong>${sName}</strong>
                <span style="color:var(--muted);font-size:11px"> #${st.stop_code}</span>
                ${st.gps_dist_m != null ? `<span style="color:var(--muted);font-size:10.5px"> (${t.mGpsAcc(Math.round(st.gps_dist_m))})</span>` : ''}
              </td>
              <td style="font-family:ui-monospace,monospace;font-weight:700"><span class="ltr">${st.actual_time || '—'}</span></td>
              <td><span class="ltr">${st.elapsed_min != null ? `${st.elapsed_min.toFixed(1)} ${t.minShort}` : '—'}</span></td>
              <td class="${stepCls}"><span class="ltr">${st.step_min != null ? `+${st.step_min.toFixed(1)} ${t.minShort}` : '—'}</span></td>
              <td style="color:var(--muted)"><span class="ltr">${st.sched_elapsed_min != null ? `${st.sched_elapsed_min.toFixed(1)} ${t.minShort}` : '—'}</span></td>
              <td style="color:${delCol};font-weight:700"><span class="ltr">${del != null ? `${del >= 0 ? '+' : ''}${del.toFixed(1)} ${t.minShort}` : '—'}</span></td>
            </tr>
          `;
        }).join('');

        bodyEl.style.padding = '0';
        bodyEl.innerHTML = `
          <div class="stop-prog-wrap">
            <table class="stop-prog-table">
              <thead>
                <tr>
                  <th>${t.mThSeq}</th>
                  <th>${t.mThStop}</th>
                  <th>${t.mThActTime}</th>
                  <th>${t.mThElapsed}</th>
                  <th>${t.mThStep}</th>
                  <th>${t.mThSched}</th>
                  <th>${t.mThDelay}</th>
                </tr>
              </thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
        `;
      }).catch(() => {
        if (STATE.modalOpenSeq !== seq) return;
        const bodyEl = $(`modalLegStopsBody_${i}`);
        if (bodyEl) bodyEl.textContent = t.mStopsUnavailable;
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Offline HTML Report (snapshot mode)
  // ---------------------------------------------------------------------------
  const escHtml = v => String(v ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));

  function fmtStamp(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return d.toLocaleString(STATE.lang === 'he' ? 'he-IL' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' });
  }

  function downloadBlob(content, filename, mime) {
    const blob = new Blob([content], { type: mime });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  }

  function snapshotFileBase() {
    const b = STATE.bundle || {};
    const last = (b.dates || [])[Math.max(0, (b.dates || []).length - 1)] || 'report';
    return `door2door_${b.mode === 'address' ? 'address' : 'stop'}_${last}`;
  }

  function downloadTripsCsv() {
    const items = normalizeItems(STATE.bundle);
    const cols = ['option', 'option_id', 'date', 'dow', 'depart', 'arrive', 'minutes', 'ride_min', 'ride1_min', 'transfer_wait_min',
      'ride2_min', 'leg1_arr', 'leg2_dep', 'segments_min', 'in_view_filter'];
    const q = v => {
      const str = v == null ? '' : String(v);
      return /[",\n\r]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
    };
    const lines = [cols.join(',')];
    items.forEach(it => {
      const inView = new Set(filterItemTrips(it));
      it.trips.forEach(tr => {
        lines.push([
          it.label, it.id, tr.d, tr.w, tr.o, tr.a, tr.dur, tr.ride_min, tr.ride1_min, tr.transfer_wait_min,
          tr.ride2_min, tr.leg1_arr, tr.leg2_dep, Array.isArray(tr.s) ? tr.s.join(' | ') : '', inView.has(tr) ? 1 : 0,
        ].map(q).join(','));
      });
    });
    downloadBlob('\ufeff' + lines.join('\r\n'), `${snapshotFileBase()}_trips.csv`, 'text/csv;charset=utf-8');
  }

  function renderSnapshotSummary() {
    if (!SNAP) return;
    const box = $('snapshotSummary');
    const t = T();
    const b = STATE.bundle || {};
    const p = b.params || {};
    const isAddr = b.mode === 'address';
    const dates = b.dates || [];
    const yn = v => (v ? t.yes : t.no);
    const placeTxt = o => {
      if (!o) return '—';
      if (o.label) return escHtml(o.label);
      return `${escHtml(stopLabel(o))}${o.stop_code ? ` <span class="ltr">#${o.stop_code}</span>` : ''}`;
    };
    const placeSub = o => (o && !o.label && o.city ? escHtml(o.city) : (o && o.lat != null ? `<span class="ltr">${Number(o.lat).toFixed(5)}, ${Number(o.lon).toFixed(5)}</span>` : ''));
    const item = (k, v, sub, wide) => `<div class="snap-item${wide ? ' wide' : ''}"><div class="k">${k}</div><div class="v">${v}</div>${sub ? `<div class="s">${sub}</div>` : ''}</div>`;

    const cells = [];
    cells.push(item(t.optMode, isAddr ? t.modeAddr : t.modeStop));
    cells.push(item(t.optOrigin, placeTxt(b.origin), placeSub(b.origin)));
    cells.push(item(t.optDest, placeTxt(b.dest), placeSub(b.dest)));
    if (isAddr) {
      if (b.straight_km != null) cells.push(item(t.optStraight, `<span class="ltr">${b.straight_km} km</span>`));
      const mw = b.max_walk_m ?? p.max_walk_m;
      if (mw != null) cells.push(item(t.optMaxWalk, `<span class="ltr">${Number(mw).toLocaleString()}m</span>`));
      const at = b.allow_transfers ?? p.allow_transfers;
      if (at != null) cells.push(item(t.optTransfers, yn(at)));
    } else {
      const r = b.radius_m ?? p.radius_m ?? 0;
      cells.push(item(t.optRadius, r ? `<span class="ltr">${r}m</span>` : t.optRadiusExact));
      const lines = (b.analyses || []).map(a => `${escHtml(a.line.route_short_name)} (${escHtml(a.line.agency_name)})`);
      cells.push(item(t.optLines, lines.length ? lines.join(', ') : '—', b.available_lines_count != null ? t.optLinesSub(b.available_lines_count) : ''));
    }
    cells.push(item(t.optLookback, t.optLookbackVal(dates.length), dates.length ? `<span class="ltr">${dates[0]} → ${dates[dates.length - 1]}</span>` : ''));
    const availSnapDows = getBundleAvailableDows(b);
    const activeSnapDows = availSnapDows.filter(d => STATE.dows.has(d));
    const fmtDowList = list => list.map(d => t.dowShort[d] || d).join(', ');
    cells.push(item(
      t.optDaysOfWeek,
      fmtDowList(availSnapDows),
      activeSnapDows.length < availSnapDows.length ? `${t.optActiveDays}: ${fmtDowList(activeSnapDows)}` : ''
    ));
    const hol = b.skipped_holidays || [];
    const holList = hol.map(h => `<span class="ltr">${h.date}</span> ${escHtml(STATE.lang === 'en' ? h.en : h.he)}`).join(' • ');
    cells.push(item(t.optHolidays, yn(p.exclude_holidays ?? true), hol.length ? `${t.optHolidaysSkipped(hol.length)}: ${holList}` : ''));
    const sMin = b.start_min ?? p.start_min, eMin = b.end_min ?? p.end_min;
    if (sMin != null && eMin != null) cells.push(item(t.optServerWindow, `<span class="ltr">${fmtMin(sMin)}–${fmtMin(eMin)}</span>`, t.optServerWindowSub));
    cells.push(item(t.optCount, String(((isAddr ? b.itineraries : b.analyses) || []).length)));
    const car = getEffectiveCarProfile(b.car_comparison, STATE.dows);
    const items = normalizeItems(b);
    const activeOpt = items[STATE.activeIdx] || items[0] || null;
    const activeDurs = activeOpt ? filterItemTrips(activeOpt).map(x => x.dur) : [];
    const cwSnap = getCarWindowStats(car, STATE.startMin, STATE.endMin);
    let carSub = '';
    if (cwSnap) {
      const hasWorstSnap = cwSnap.pessTotalMin != null && cwSnap.pessTotalMin > cwSnap.totalMin + 0.5;
      const carRefSnap = hasWorstSnap ? cwSnap.pessTotalMin : cwSnap.totalMin;
      const timeTxt = hasWorstSnap
        ? `<span class="ltr">${cwSnap.totalMin.toFixed(1)}–${cwSnap.pessTotalMin.toFixed(1)}</span> ${t.minShort}`
        : `<span class="ltr">${cwSnap.totalMin.toFixed(1)}</span> ${t.minShort}`;
      let cmpTxt = '';
      if (activeDurs.length) {
        const p90Val = pct(activeDurs, 90);
        const diffP90 = p90Val - carRefSnap;
        const p90Cmp = diffP90 <= -2.0
          ? t.carVerdictTransitWins(Math.abs(diffP90).toFixed(1), hasWorstSnap)
          : (diffP90 >= 2.0 ? t.carVerdictCarWins(diffP90.toFixed(1), hasWorstSnap) : t.carVerdictTie(hasWorstSnap));
        cmpTxt = ` • ${t.carVerdictP90(p90Val.toFixed(1), p90Cmp)}`;
      }
      carSub = `${timeTxt}${cmpTxt}`;
    }
    cells.push(item(t.optCar, car && car.hourly
      ? `${car.provider === 'google_routes' ? 'Google Routes' : 'TomTom'} • <span class="ltr">${car.distance_km} km</span>`
      : t.optCarNone, carSub));
    if (b.elapsed_sec != null) cells.push(item(t.optElapsed, `<span class="ltr">${b.elapsed_sec}s</span>`));
    const nRides = Object.keys((SNAP.ride_stops && SNAP.ride_stops.rides) || {}).length;
    cells.push(item(t.optGpsEmbedded, t.optGpsEmbeddedVal(nRides.toLocaleString())));

    // All-options comparison table (live: reflects current window / day filter / Timed Exit)
    const rows = items.map((it, idx) => {
      const durs = filterItemTrips(it).map(x => x.dur);
      const f = v => (durs.length ? `<span class="ltr">${v.toFixed(1)}</span>` : '—');
      const srcTxt = it.dataSource === 'dedicated_track_gtfs'
        ? t.srcRail
        : (it.dataSource === 'hybrid_gps_rail'
            ? t.srcHybrid
            : (it.dataSource === 'gtfs_fallback'
                ? t.srcFallback
                : (it.dataSource === 'partial_gtfs_fallback' ? t.srcPartialFallback : t.srcGps)));
      return `<tr data-opt-idx="${idx}" class="${idx === STATE.activeIdx ? 'active-opt' : ''}">
        <td>${it.legs.map(l => modeIcon(l.mode)).join('')} ${escHtml(it.label)}</td>
        <td><strong>${escHtml(it.reliability && it.reliability.grade || '—')}</strong></td>
        <td>${f(mean(durs))}</td>
        <td>${f(pct(durs, 50))}</td>
        <td>${f(pct(durs, 90))}</td>
        <td><span class="ltr">${durs.length}/${it.trips.length}</span></td>
        <td><span class="ltr">${Number(it.totalWalkMin || 0).toFixed(1)}</span></td>
        <td><span class="ltr">${Number(it.schedMin || 0).toFixed(1)}</span></td>
        <td>${srcTxt}</td>
      </tr>`;
    }).join('');

    box.innerHTML = `
      <div class="snap-head">
        <div>
          <h2>📄 ${t.snapTitle} <span class="snap-badge">${t.snapBadge}</span></h2>
          <div class="card-note">${t.snapExported(fmtStamp(SNAP.exported_at), fmtStamp(b.generated_at))}</div>
        </div>
        <div class="snap-actions">
          <button class="btn btn-sm" id="snapBtnPrint">${t.btnPrint}</button>
          <button class="btn btn-sm" id="snapBtnCsv">${t.btnCsv}</button>
          <button class="btn btn-sm" id="snapBtnJson">${t.btnJson}</button>
        </div>
      </div>
      <div class="snap-grid">${cells.join('')}</div>
      ${items.length ? `
        <div class="table-wrap" style="max-height:none">
          <table class="snap-options-table">
            <thead><tr>
              <th>${t.snapOptsTitle}</th><th>${t.colGrade}</th><th>${t.colMean}</th><th>${t.colMedian}</th><th>${t.colP90}</th>
              <th>${t.colTrips}</th><th>${t.colWalk}</th><th>${t.colSched}</th><th>${t.colSource}</th>
            </tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>` : ''}
      <div class="snap-note">${t.snapNote}</div>
    `;
    $('snapBtnPrint').addEventListener('click', () => window.print());
    $('snapBtnCsv').addEventListener('click', downloadTripsCsv);
    $('snapBtnJson').addEventListener('click', () =>
      downloadBlob(JSON.stringify(STATE.bundle, null, 2), `${snapshotFileBase()}.json`, 'application/json'));
    box.querySelectorAll('tr[data-opt-idx]').forEach(tr => {
      tr.addEventListener('click', () => {
        STATE.activeIdx = parseInt(tr.dataset.optIdx, 10) || 0;
        STATE.activeId = items[STATE.activeIdx] ? items[STATE.activeIdx].id : null;
        renderResults();
      });
    });
  }

  function syncFetchDowPills() {
    const isExactWork = STATE.fetchDows.size === WORK_DOWS.length && WORK_DOWS.every(d => STATE.fetchDows.has(d));
    document.querySelectorAll('#fetchDowPills .pill').forEach(btn => {
      const fd = btn.dataset.fdow;
      if (fd === 'WORK') btn.classList.toggle('active', isExactWork);
      else btn.classList.toggle('active', STATE.fetchDows.has(fd));
    });
    const hint = $('fetchDowHint');
    if (hint) {
      if (STATE.bundle && !SNAP) {
        const avail = new Set(getBundleAvailableDows(STATE.bundle));
        const hasUnfetched = [...STATE.fetchDows].some(d => !avail.has(d));
        hint.textContent = hasUnfetched ? T().fetchDowAddedHint : '';
        hint.classList.toggle('hidden', !hasUnfetched);
      } else {
        hint.classList.add('hidden');
      }
    }
  }

  function syncDowPills() {
    const t = T();
    const avail = STATE.bundle ? getBundleAvailableDows(STATE.bundle) : [...WORK_DOWS];
    const availSet = new Set(avail);
    const activeAvail = avail.filter(d => STATE.dows.has(d));
    if (STATE.bundle && !activeAvail.length) {
      STATE.dows = new Set(avail);
    }
    const allSelected = avail.every(d => STATE.dows.has(d));
    document.querySelectorAll('#dowPills .pill').forEach(btn => {
      const bd = btn.dataset.dow;
      if (bd === 'ALL') {
        btn.classList.toggle('active', allSelected);
        btn.classList.remove('unfetched', 'hidden');
        btn.disabled = false;
        btn.title = '';
        return;
      }
      const isAvail = availSet.has(bd);
      const isClassicWorkOnly = avail.length === WORK_DOWS.length && WORK_DOWS.every(d => availSet.has(d));
      if (bd === 'Fri' && !isAvail && isClassicWorkOnly) {
        btn.classList.add('hidden');
        btn.classList.remove('active', 'unfetched');
        btn.disabled = true;
        return;
      }
      btn.classList.remove('hidden');
      btn.disabled = !isAvail;
      btn.classList.toggle('unfetched', !isAvail);
      btn.classList.toggle('active', isAvail && STATE.dows.has(bd));
      btn.title = isAvail ? `${t.dowFull[bd]} — ${t.dowTipHint}` : t.dowUnfetchedTip;
    });
  }

  function toggleResultDow(day) {
    const avail = getBundleAvailableDows(STATE.bundle);
    if (!avail.includes(day)) return;
    const activeAvail = avail.filter(d => STATE.dows.has(d));
    if (STATE.dows.has(day)) {
      if (activeAvail.length <= 1) {
        STATE.dows = new Set(avail);
      } else {
        STATE.dows = new Set(activeAvail.filter(d => d !== day));
      }
    } else {
      STATE.dows = new Set([...activeAvail, day]);
    }
    syncDowPills();
    if (STATE.bundle) renderResults();
  }

  function soloResultDow(day) {
    const avail = getBundleAvailableDows(STATE.bundle);
    if (!avail.includes(day)) return;
    const activeAvail = avail.filter(d => STATE.dows.has(d));
    if (activeAvail.length === 1 && activeAvail[0] === day) {
      STATE.dows = new Set(avail);
    } else {
      STATE.dows = new Set([day]);
    }
    syncDowPills();
    if (STATE.bundle) renderResults();
  }

  function initSnapshot() {
    const v = SNAP.view || {};
    const b = SNAP.bundle || {};
    const p = b.params || {};
    const root = document.documentElement;
    root.classList.add('snapshot-mode');
    if (v.theme === 'light' || v.theme === 'dark') root.setAttribute('data-theme', v.theme);

    STATE.lang = SNAP.lang === 'en' ? 'en' : 'he';
    STATE.mode = b.mode === 'address' ? 'address' : 'stop';
    STATE.cartoKey = SNAP.carto_key || '';
    STATE.bundle = b;

    const sMin = v.start_min ?? b.start_min ?? p.start_min;
    const eMin = v.end_min ?? b.end_min ?? p.end_min;
    if (typeof sMin === 'number' && typeof eMin === 'number' && sMin < eMin) { STATE.startMin = sMin; STATE.endMin = eMin; }
    const avail = getBundleAvailableDows(b);
    if (Array.isArray(v.dows) && v.dows.length) {
      const validV = v.dows.filter(d => avail.includes(d));
      STATE.dows = new Set(validV.length ? validV : avail);
    } else {
      STATE.dows = new Set(avail);
    }
    STATE.fetchDows = new Set(avail);
    STATE.carParkingMin = Number(v.car_parking_min) || 0;
    STATE.showCarOnMap = !!v.show_car_on_map;
    if (v.sort_key) STATE.sortKey = v.sort_key;
    STATE.sortAsc = !!v.sort_asc;

    $('chkTimedExit').checked = !!v.timed_exit;
    $('chkHolidays').checked = p.exclude_holidays !== false;
    $('chkTransfers').checked = (b.allow_transfers ?? p.allow_transfers) !== false;
    STATE.maxWalkM = Math.max(200, Math.min(2000, b.max_walk_m || p.max_walk_m || 1000));
    STATE.radiusM = b.radius_m ?? p.radius_m ?? 0;
    STATE.numDays = (b.dates || []).length || STATE.numDays;

    if (STATE.mode === 'address') {
      STATE.originPlace = b.origin ? { kind: 'address', ...b.origin } : null;
      STATE.destPlace = b.dest ? { kind: 'address', ...b.dest } : null;
    } else {
      STATE.originStop = b.origin || null;
      STATE.destStop = b.dest || null;
    }

    syncTimeSelects();
    syncPresetHighlight(`${fmtMin(STATE.startMin)}-${fmtMin(STATE.endMin)}`);
    syncWalkSliderUI();
    syncFetchDowPills();
    syncDowPills();

    if (v.active_id) {
      STATE.activeId = String(v.active_id);
      const idx = normalizeItems(b).findIndex(it => String(it.id) === String(v.active_id));
      STATE.activeIdx = idx >= 0 ? idx : 0;
    }
    $('resultsArea').classList.remove('hidden');
    syncModeUI(); // -> applyStaticStrings() -> renderResults() -> renderSnapshotSummary()
  }

  async function exportHtmlReport() {
    if (!STATE.activeJobId || !STATE.bundle) return;
    const btn = $('btnExportHtml');
    let activeId = '';
    try {
      const items = normalizeItems(STATE.bundle);
      activeId = items[STATE.activeIdx] ? String(items[STATE.activeIdx].id) : '';
    } catch {}
    const q = new URLSearchParams({
      lang: STATE.lang,
      start_min: String(STATE.startMin),
      end_min: String(STATE.endMin),
      dows: ALL_DOWS.filter(d => STATE.dows.has(d)).join(','),
      active_id: activeId,
      timed_exit: String(!!$('chkTimedExit').checked),
      car_parking_min: String(STATE.carParkingMin || 0),
      show_car_on_map: String(!!STATE.showCarOnMap),
      sort_key: STATE.sortKey,
      sort_asc: String(!!STATE.sortAsc),
      theme: document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark',
    });
    const url = `/api/jobs/${STATE.activeJobId}/export?${q}`;
    btn.disabled = true;
    btn.textContent = T().btnExporting;
    try {
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}: ${await resp.text()}`);
      const cd = resp.headers.get('Content-Disposition') || '';
      const m = /filename="?([^";]+)"?/i.exec(cd);
      downloadBlob(await resp.blob(), m ? m[1] : 'door2door_report.html', 'text/html;charset=utf-8');
    } catch (e) {
      // Fallback: let the browser handle the download directly
      window.location.href = url;
    } finally {
      btn.disabled = false;
      btn.textContent = T().btnExport;
    }
  }

  function syncPresetHighlight(val) {
    document.querySelectorAll('#presetPills .pill').forEach(b => b.classList.toggle('active', b.dataset.preset === val));
  }

  function wireEvents() {
    setupAutocomplete('origin');
    setupAutocomplete('dest');

    $('modeTabs').addEventListener('click', e => {
      const tab = e.target.closest('.mode-tab');
      if (!tab) return;
      STATE.mode = tab.dataset.mode;
      syncModeUI();
      if (STATE.mode === 'stop' && !STATE.originStop) selectStopPairByCodes(25609, 27065, 0);
    });

    $('btnToggleMapPicker').addEventListener('click', () => {
      const box = $('pickerMapBox');
      const open = box.style.display !== 'block';
      box.style.display = open ? 'block' : 'none';
      if (open) ensurePickerMap();
    });

    $('pinModeOrig').addEventListener('click', () => {
      STATE.pinTarget = 'origin';
      $('pinModeOrig').classList.add('active');
      $('pinModeDest').classList.remove('active');
    });
    $('pinModeDest').addEventListener('click', () => {
      STATE.pinTarget = 'dest';
      $('pinModeDest').classList.add('active');
      $('pinModeOrig').classList.remove('active');
    });

    $('btnReverse').addEventListener('click', async () => {
      await resolveFieldIfDirty('origin');
      await resolveFieldIfDirty('dest');
      if (STATE.mode === 'address') {
        const tmp = STATE.originPlace;
        setPlaceUI('origin', STATE.destPlace);
        setPlaceUI('dest', tmp);
        updatePickerPins();
      } else {
        if (!STATE.originStop || !STATE.destStop) return;
        const rev = await apiJson(`/api/routes/reverse?origin=${STATE.originStop.stop_code}&dest=${STATE.destStop.stop_code}`);
        if (rev.origin_stop && rev.dest_stop) {
          setStopUI('origin', rev.origin_stop);
          setStopUI('dest', rev.dest_stop);
        }
        await discoverDirectLines();
      }
      if (STATE.startMin === 7 * 60 + 30 && STATE.endMin === 8 * 60 + 45) {
        STATE.startMin = 15 * 60 + 30; STATE.endMin = 17 * 60; syncPresetHighlight('15:30-17:00'); syncTimeSelects();
      } else if (STATE.startMin === 15 * 60 + 30 && STATE.endMin === 17 * 60) {
        STATE.startMin = 7 * 60 + 30; STATE.endMin = 8 * 60 + 45; syncPresetHighlight('07:30-08:45'); syncTimeSelects();
      }
    });

    $('maxWalkSlider').addEventListener('input', e => {
      STATE.maxWalkM = parseInt(e.target.value);
      syncWalkSliderUI();
      savePrefs();
    });

    $('chkTimedExit').addEventListener('change', () => {
      savePrefs();
      if (STATE.bundle) renderResults();
    });
    ['chkTransfers', 'chkHolidays'].forEach(id => {
      if ($(id)) $(id).addEventListener('change', savePrefs);
    });

    if ($('fetchDowPills')) {
      $('fetchDowPills').addEventListener('click', e => {
        const btn = e.target.closest('button[data-fdow]');
        if (!btn) return;
        const fd = btn.dataset.fdow;
        if (fd === 'WORK') {
          STATE.fetchDows = new Set(WORK_DOWS);
        } else if (e.shiftKey || e.altKey) {
          STATE.fetchDows = new Set([fd]);
        } else if (STATE.fetchDows.has(fd)) {
          if (STATE.fetchDows.size > 1) STATE.fetchDows.delete(fd);
          else STATE.fetchDows = new Set(WORK_DOWS);
        } else {
          STATE.fetchDows.add(fd);
        }
        syncFetchDowPills();
        savePrefs();
        if (STATE.bundle) {
          const avail = getBundleAvailableDows(STATE.bundle);
          const inter = avail.filter(d => STATE.fetchDows.has(d));
          if (inter.length) {
            STATE.dows = new Set(inter);
            renderResults();
          }
        }
      });
      $('fetchDowPills').addEventListener('dblclick', e => {
        const btn = e.target.closest('button[data-fdow]');
        if (!btn || btn.dataset.fdow === 'WORK') return;
        STATE.fetchDows = new Set([btn.dataset.fdow]);
        syncFetchDowPills();
        savePrefs();
        if (STATE.bundle) {
          const avail = getBundleAvailableDows(STATE.bundle);
          if (avail.includes(btn.dataset.fdow)) {
            STATE.dows = new Set([btn.dataset.fdow]);
            renderResults();
          }
        }
      });
    }

    $('radiusPills').addEventListener('click', e => {
      const btn = e.target.closest('button[data-radius]');
      if (!btn) return;
      STATE.radiusM = parseInt(btn.dataset.radius);
      document.querySelectorAll('#radiusPills .pill').forEach(b => b.classList.toggle('active', b === btn));
      savePrefs();
      discoverDirectLines();
    });

    $('daysPills').addEventListener('click', e => {
      const btn = e.target.closest('button[data-days]');
      if (!btn) return;
      STATE.numDays = parseInt(btn.dataset.days);
      document.querySelectorAll('#daysPills .pill').forEach(b => b.classList.toggle('active', b === btn));
      savePrefs();
    });

    $('presetPills').addEventListener('click', e => {
      const btn = e.target.closest('button[data-preset]');
      if (!btn) return;
      const [s, en] = btn.dataset.preset.split('-');
      const toM = str => parseInt(str.slice(0, 2)) * 60 + parseInt(str.slice(3, 5));
      STATE.startMin = toM(s); STATE.endMin = toM(en);
      syncPresetHighlight(btn.dataset.preset); syncTimeSelects();
      savePrefs();
      if (STATE.bundle) renderResults();
    });

    $('startSel').addEventListener('change', e => {
      STATE.startMin = parseInt(e.target.value, 10);
      if (STATE.startMin >= STATE.endMin) {
        const nextEnd = STATE.startMin + 75;
        STATE.endMin = nextEnd > 23 * 60 ? 23 * 60 + 59 : nextEnd;
        syncTimeSelects();
      }
      syncPresetHighlight('');
      savePrefs();
      if (STATE.bundle) renderResults();
    });
    $('endSel').addEventListener('change', e => {
      STATE.endMin = parseInt(e.target.value, 10);
      if (STATE.endMin <= STATE.startMin) {
        const prevStart = STATE.endMin - 75;
        STATE.startMin = prevStart < 5 * 60 ? 0 : Math.floor(prevStart / 15) * 15;
        syncTimeSelects();
      }
      syncPresetHighlight('');
      savePrefs();
      if (STATE.bundle) renderResults();
    });

    let lastDowClick = { day: null, ts: 0, wasSolo: false };
    const handleResultDowClick = (d, e) => {
      if (e.detail >= 2) return;
      const avail = getBundleAvailableDows(STATE.bundle);
      const activeAvail = avail.filter(x => STATE.dows.has(x));
      lastDowClick = { day: d, ts: Date.now(), wasSolo: activeAvail.length === 1 && activeAvail[0] === d };
      if (e.shiftKey || e.altKey) soloResultDow(d);
      else toggleResultDow(d);
    };
    const handleResultDowDblClick = d => {
      if (lastDowClick.day === d && (Date.now() - lastDowClick.ts) < 500 && lastDowClick.wasSolo) {
        // First click already restored ALL from solo; keep ALL instead of re-soloing
        return;
      }
      soloResultDow(d);
    };

    $('dowPills').addEventListener('click', e => {
      const btn = e.target.closest('button[data-dow]');
      if (!btn || btn.disabled) return;
      const d = btn.dataset.dow;
      if (d === 'ALL') {
        STATE.dows = new Set(getBundleAvailableDows(STATE.bundle));
        syncDowPills();
        if (STATE.bundle) renderResults();
      } else {
        handleResultDowClick(d, e);
      }
    });
    $('dowPills').addEventListener('dblclick', e => {
      const btn = e.target.closest('button[data-dow]');
      if (!btn || btn.disabled || btn.dataset.dow === 'ALL') return;
      handleResultDowDblClick(btn.dataset.dow);
    });
    $('dowChart').addEventListener('click', e => {
      const grp = e.target.closest('.d-bar-group');
      if (!grp || !grp.dataset.dow) return;
      handleResultDowClick(grp.dataset.dow, e);
    });
    $('dowChart').addEventListener('dblclick', e => {
      const grp = e.target.closest('.d-bar-group');
      if (!grp || !grp.dataset.dow) return;
      handleResultDowDblClick(grp.dataset.dow);
    });

    document.querySelectorAll('th[data-sort]').forEach(th => {
      th.addEventListener('click', () => {
        const k = th.dataset.sort;
        if (STATE.sortKey === k) STATE.sortAsc = !STATE.sortAsc;
        else { STATE.sortKey = k; STATE.sortAsc = false; }
        if (STATE.bundle) renderResults();
      });
    });

    $('btnAnalyze').addEventListener('click', startAnalysis);

    $('btnSaveCommute').addEventListener('click', async () => {
      if (!(await resolveFieldIfDirty('origin')) || !(await resolveFieldIfDirty('dest'))) return;
      const isAddr = STATE.mode === 'address';
      if (isAddr && (!STATE.originPlace || !STATE.destPlace)) return;
      if (!isAddr && (!STATE.originStop || !STATE.destStop)) return;
      const defName = isAddr
        ? `${STATE.originPlace.label} ${dirArrow()} ${STATE.destPlace.label}`
        : `${stopLabel(STATE.originStop)} ${dirArrow()} ${stopLabel(STATE.destStop)}`;
      const name = window.prompt(T().savePrompt, defName);
      if (!name) return;
      const prefDays = ALL_DOWS.filter(d => STATE.fetchDows.has(d)).join(',');
      const body = isAddr
        ? {
            name, mode: 'address',
            origin_label: STATE.originPlace.label, origin_lat: STATE.originPlace.lat, origin_lon: STATE.originPlace.lon,
            dest_label: STATE.destPlace.label, dest_lat: STATE.destPlace.lat, dest_lon: STATE.destPlace.lon,
            radius_m: STATE.maxWalkM, preferred_start: fmtMin(STATE.startMin), preferred_end: fmtMin(STATE.endMin),
            preferred_days: prefDays,
          }
        : {
            name, mode: 'stop',
            origin_stop_code: STATE.originStop.stop_code, dest_stop_code: STATE.destStop.stop_code,
            radius_m: STATE.radiusM, preferred_start: fmtMin(STATE.startMin), preferred_end: fmtMin(STATE.endMin),
            preferred_days: prefDays,
          };
      await apiJson('/api/commutes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      loadBookmarks();
    });

    $('btnExportHtml').addEventListener('click', exportHtmlReport);

    $('btnRefreshGtfs').addEventListener('click', async () => {
      const btn = $('btnRefreshGtfs');
      btn.disabled = true;
      try {
        const { job_id } = await apiJson('/api/gtfs/refresh', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ download: true }),
        });
        watchJob(job_id, T().progressGtfsTitle, () => { btn.disabled = false; loadHealth(); });
      } catch (e) { btn.disabled = false; alert(e.message); }
    });

    $('langToggle').addEventListener('click', () => {
      STATE.lang = STATE.lang === 'he' ? 'en' : 'he';
      savePrefs();
      if (STATE.mode === 'stop') {
        if (STATE.originStop) setStopUI('origin', STATE.originStop);
        if (STATE.destStop) setStopUI('dest', STATE.destStop);
      }
      applyStaticStrings();
      loadHealth();
    });

    $('themeToggle').addEventListener('click', () => {
      const root = document.documentElement;
      const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
      root.setAttribute('data-theme', next);
      savePrefs();
      applyStaticStrings();
    });

    $('modalCloseBtn').addEventListener('click', closeTripModal);
    $('tripModalBackdrop').addEventListener('click', e => {
      if (e.target === $('tripModalBackdrop')) closeTripModal();
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && !$('tripModalBackdrop').classList.contains('hidden')) {
        closeTripModal();
      }
    });

    $('btnToggleCarMap').addEventListener('click', () => {
      STATE.showCarOnMap = !STATE.showCarOnMap;
      savePrefs();
      if (STATE.bundle) renderResults();
    });

    const syncSharedPrefs = () => {
      if (SNAP) return;
      const cLang = getSharedCookie('nanoclaw_lang');
      const cTheme = getSharedCookie('nanoclaw_theme');
      let changed = false;
      if ((cLang === 'he' || cLang === 'en') && cLang !== STATE.lang) {
        STATE.lang = cLang;
        changed = true;
      }
      const curTheme = document.documentElement.getAttribute('data-theme') || 'dark';
      if ((cTheme === 'light' || cTheme === 'dark') && cTheme !== curTheme) {
        document.documentElement.setAttribute('data-theme', cTheme);
        try { localStorage.setItem(LS_THEME, cTheme); } catch {}
        changed = true;
      }
      if (changed) {
        if (STATE.mode === 'stop') {
          if (STATE.originStop) setStopUI('origin', STATE.originStop);
          if (STATE.destStop) setStopUI('dest', STATE.destStop);
        }
        applyStaticStrings();
        loadHealth();
      }
    };
    window.addEventListener('focus', syncSharedPrefs);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) syncSharedPrefs();
    });
  }

  async function init() {
    populateTimeSelects();
    wireEvents();
    if (SNAP) { initSnapshot(); return; }

    const restored = loadPrefs();
    // Pre-populate default public Tel Aviv landmark commute only if no prior search saved
    if (!STATE.originPlace) {
      STATE.originPlace = { kind: 'address', label: 'דיזנגוף 50, תל אביב יפו', sublabel: 'תל אביב יפו', lat: 32.0753, lon: 34.7751 };
    }
    if (!STATE.destPlace) {
      STATE.destPlace = { kind: 'address', label: 'חיים לבנון 55, תל אביב יפו', sublabel: 'תל אביב יפו', lat: 32.1133, lon: 34.8044 };
    }

    // Sync restored UI pills, selects, and walk slider
    syncTimeSelects();
    syncPresetHighlight(`${fmtMin(STATE.startMin)}-${fmtMin(STATE.endMin)}`);
    syncWalkSliderUI();
    syncFetchDowPills();
    document.querySelectorAll('#daysPills .pill').forEach(b => b.classList.toggle('active', parseInt(b.dataset.days, 10) === STATE.numDays));
    document.querySelectorAll('#radiusPills .pill').forEach(b => b.classList.toggle('active', parseInt(b.dataset.radius, 10) === STATE.radiusM));

    syncModeUI();
    if (restored && STATE.mode === 'stop' && STATE.originStop && STATE.destStop) {
      discoverDirectLines();
    }
    await Promise.all([loadHealth(), loadBookmarks()]);
  }

  // Live server verification happens via curl + node --check
  init();
})();
