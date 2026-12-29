/**
 * LOCAL — Shared Story, Route, Stop & Assistant Data
 * Uses real Wikimedia Commons photography with local offline fallback images.
 */
window.LOCAL_DATA = {
  stories: [
    {
      id: 'yarada-lamp',
      title: 'The Coastal Lamp of Yarada Headland',
      titleTe: 'యారాడ కొండ తీర దీపం',
      kind: 'oral',
      category: 'oral',
      badgeLabel: 'Oral Tradition',
      detailBadgeLabel: 'Oral Tradition · Reviewed',
      badgeIcon: 'forum',
      badgeVariant: 'tertiary',
      location: 'Yarada · 4.2 km',
      distanceLabel: 'Yarada · 4.2 km away',
      duration: '02:18',
      durationSec: 138,
      initialTime: '00:46',
      initialProgress: 33.3,
      langMeta: '02:18 · తెలుగు + EN',
      audioDialect: 'Original Audio: Telugu (Coastal Dialect)',
      image: 'https://upload.wikimedia.org/wikipedia/commons/1/19/Yarada_Beach.jpg',
      fallbackImage: './assets/images/yarada-headland.jpg',
      imageCredit: 'Photo via Wikimedia Commons',
      imageAlt: 'Yarada Beach and Eastern Ghats headland overlooking the Bay of Bengal in Visakhapatnam',
      summary: 'Satyam Naidu shares how fishermen lit a cliffside oil lamp to guide wooden catamarans home before the Dolphin\'s Nose lighthouse.',
      shortSummary: 'Satyam Naidu shares how fishermen lit a cliffside oil lamp to guide catamarans home before the lighthouse.',
      speakerInitials: 'SN',
      speakerName: 'Satyam Naidu',
      speakerRole: 'Retired boatbuilder · Recorded in తెలుగు',
      transcriptEn: [
        '"Before the modern beam on Dolphin\'s Nose was built, our grandfathers watched for a brass oil lamp tucked inside the Yarada rock shelf. On monsoon nights, when the waves hid the shoreline, that single steady flame told every catamaran crew where the calm cove lay."',
        '"Even today, older families bring sesame oil up the cliff path on Kartika Pournami to remember the boats that returned safely."'
      ],
      transcriptTe: [
        '"డాల్ఫిన్స్ నోస్ లైట్‌హౌస్ రాకముందు, మా తాతలు యారాడ కొండ అంచున ఉన్న ఇత్తడి దీపాన్ని చూసి పడవలను ఒడ్డుకు చేర్చేవారు. వానాకాలం రాత్రుల్లో అలలు తీరాన్ని కప్పేసినప్పుడు, ఆ ఒక్క దీపం వెలుగు మాకు దారి చూపేది."',
        '"ఇప్పటికీ కార్తీక పౌర్ణమి రోజున పెద్దవాళ్ళు ఆ కొండ దారిలో నువ్వుల నూనె తీసుకెళ్లి దీపం వెలిగిస్తారు."'
      ],
      noteLabel: 'Oral Tradition:',
      noteBody: 'Passed down by Yarada fishing families. Verified maritime records confirm the Dolphin\'s Nose Lighthouse was commissioned in 1957.',
      routeCtaLabel: 'Add Yarada Headland to my route',
      routeCtaDur: 'full'
    },
    {
      id: 'kurupam-spice',
      title: 'Kurupam Market Spice Ledger',
      titleTe: 'కురుపాం మార్కెట్ సుగంధ ద్రవ్యాల లెక్కలు',
      kind: 'verified',
      category: 'heritage',
      badgeLabel: 'Verified Fact',
      detailBadgeLabel: 'Verified Fact · Reviewed',
      badgeIcon: 'verified',
      badgeVariant: 'secondary',
      location: 'One Town · 1.4 km',
      distanceLabel: 'One Town · 1.4 km away',
      duration: '01:45',
      durationSec: 105,
      initialTime: '00:28',
      initialProgress: 26.7,
      langMeta: '01:45 · Telugu & EN',
      audioDialect: 'Original Audio: Telugu (Old Town)',
      image: 'https://upload.wikimedia.org/wikipedia/commons/2/2f/Shop_selling_spices%2C_at_Khari_Baoli%2C_Old_Delhi.jpg',
      fallbackImage: './assets/images/kurupam-spice-merchant.jpg',
      imageCredit: 'Photo via Wikimedia Commons',
      imageAlt: 'Traditional Indian spice merchant stall filled with sacks of chillies, turmeric, and spices',
      summary: 'Third-generation trader Rao garu walks through the 1920s sea-salt and Guntur chilli trade ledgers in Old Town.',
      shortSummary: 'Third-generation trader Rao garu walks through the 1920s sea-salt and Guntur chilli trade ledgers in Old Town.',
      speakerInitials: 'RG',
      speakerName: 'Rao Garu',
      speakerRole: 'Third-generation spice merchant · Recorded in తెలుగు',
      transcriptEn: [
        '"My grandfather wrote every sack of Guntur red chilli and coastal sea salt in cloth-bound red ledgers right behind these brass scales. Boats docking at the old Vizag harbour unloaded directly to Kurupam carts before sunrise."',
        '"The market archway still keeps the morning rhythm: traders test turmeric aroma with warm fingers before quoting the day\'s rate."'
      ],
      transcriptTe: [
        '"మా తాతయ్య గుంటూరు మిరపకాయలు, సముద్రపు ఉప్పు ప్రతి బస్తాను ఈ ఇత్తడి తక్కెడ పక్కనే ఎర్రటి బట్టల పుస్తకాల్లో రాసేవారు. సూర్యోదయానికి ముందే ఓడరేవు నుండి కురుపాం బండ్లకు సరుకు వచ్చేది."',
        '"ఇప్పటికీ ఉదయం మార్కెట్ తెరిచినప్పుడు వ్యాపారులు పసుపు వాసన చూసి ఆ రోజు ధర నిర్ణయిస్తారు."'
      ],
      noteLabel: 'Verified Fact:',
      noteBody: 'Cross-referenced with Visakhapatnam municipal trade archives from 1924 documenting Kurupam Market\'s spice and salt exchange.',
      routeCtaLabel: 'Open Kurupam Market route',
      routeCtaDur: '2h'
    },
    {
      id: 'etikoppaka-craft',
      title: 'Etikoppaka Lacquerware & Ankudu Wood',
      titleTe: 'ఏటికొప్పాక లక్క బొమ్మలు & అంకుడు కర్ర',
      kind: 'verified',
      category: 'crafts',
      badgeLabel: 'Verified Fact',
      detailBadgeLabel: 'Verified Fact · GI Craft',
      badgeIcon: 'verified',
      badgeVariant: 'secondary',
      location: 'Craft Hub',
      distanceLabel: 'Etikoppaka · 65 km SW',
      duration: '03:05',
      durationSec: 185,
      initialTime: '00:52',
      initialProgress: 28.1,
      langMeta: '03:05 · తెలుగు + EN',
      audioDialect: 'Original Audio: Telugu (Anakapalli)',
      image: 'https://upload.wikimedia.org/wikipedia/commons/3/3b/Etikoppaka_Toys_at_an_Exhibition_in_Visakhapatnam.JPG',
      fallbackImage: './assets/images/etikoppaka-artisan.jpg',
      imageCredit: 'Photo via Wikimedia Commons',
      imageAlt: 'Colorful Etikoppaka wooden lacquerware toys displayed at an exhibition in Visakhapatnam',
      summary: 'Master artisan Lakshmi Devi explains how seeds, turmeric, and tree resin create non-toxic GI-tagged toys.',
      shortSummary: 'Master artisan Lakshmi Devi explains how seeds, turmeric, and tree resin create non-toxic GI-tagged toys.',
      speakerInitials: 'LD',
      speakerName: 'Lakshmi Devi',
      speakerRole: 'Master lacquerware artisan · Recorded in తెలుగు',
      transcriptEn: [
        '"We carve soft Ankudu wood on a turning lathe until the edges are smooth enough for a baby\'s hand. Our colors never come from factory paint—turmeric gives yellow, indigo gives deep blue, and natural lac resin seals the shine with heat."',
        '"A single spinning top carries the smell of pandanus leaves we use to polish the wood while it turns."'
      ],
      transcriptTe: [
        '"మేము మెత్తని అంకుడు కర్రను తిరిగే లేత్ మీద చిన్న పిల్లల చేతులకు హాని లేకుండా మృదువుగా చెక్కుతాము. మా రంగులు రసాయనాలతో కాకుండా పసుపు, నీలి మందు మరియు సహజ లక్కతో తయారవుతాయి."',
        '"ప్రతి బొంగరానికి మేము పాలిష్ చేయడానికి వాడే మొగలి ఆకుల సువాసన ఉంటుంది."'
      ],
      noteLabel: 'Verified Fact:',
      noteBody: 'Etikoppaka Toys received Geographical Indication (GI) tag status in 2017 for natural dye lacquerware crafted in Andhra Pradesh.',
      routeCtaLabel: 'Plan a full-day craft trail',
      routeCtaDur: 'full'
    },
    {
      id: 'ins-kursura',
      title: 'Inside INS Kursura: A Submariner\'s Log',
      titleTe: 'ఐఎన్ఎస్ కుర్సురా: జలాంతర్గామి అనుభవాలు',
      kind: 'verified',
      category: 'heritage',
      badgeLabel: 'Verified Fact',
      detailBadgeLabel: 'Verified Fact · Reviewed',
      badgeIcon: 'verified',
      badgeVariant: 'secondary',
      location: 'RK Beach · 2.1 km',
      distanceLabel: 'RK Beach · 2.1 km away',
      duration: '03:12',
      durationSec: 192,
      initialTime: '00:48',
      initialProgress: 25.0,
      langMeta: '03:12 · తెలుగు + EN',
      audioDialect: 'Original Audio: Telugu & English',
      image: 'https://upload.wikimedia.org/wikipedia/commons/b/bc/INS_Kursura_%28S20%29.jpg',
      fallbackImage: './assets/images/rk-beach-kursura.jpg',
      imageCredit: 'Photo via Wikimedia Commons',
      imageAlt: 'INS Kursura (S20) submarine museum on RK Beach shoreline in Visakhapatnam',
      summary: 'Retired Petty Officer Murthy recounts life aboard the S20 submarine and how it was hauled onto RK Beach sands in 2001.',
      shortSummary: 'Retired Petty Officer Murthy recounts life aboard the S20 submarine and how it was hauled onto RK Beach sands in 2001.',
      speakerInitials: 'PM',
      speakerName: 'Petty Officer Murthy',
      speakerRole: 'Retired Indian Navy submariner · తెలుగు + EN',
      transcriptEn: [
        '"Seventy-five sailors shared narrow steel corridors inside INS Kursura for weeks under the Bay of Bengal. Every gauge, brass wheel, and bunk taught us discipline and quiet teamwork."',
        '"In 2001, engineers hauled the 91-meter hull across the beach sands on steel rollers so families in Visakhapatnam could walk inside living naval history."'
      ],
      transcriptTe: [
        '"బంగాళాఖాతం లోపల ఐఎన్ఎస్ కుర్సురా ఇనుప గదుల్లో 75 మంది నావికులు వారాల తరబడి కలిసి ఉండేవారు. ప్రతి మీటర్, ప్రతి చక్రం మాకు క్రమశిక్షణ నేర్పింది."',
        '"2001లో ఇంజనీర్లు 91 మీటర్ల ఈ జలాంతర్గామిని ఇసుకపై రోలర్ల సహాయంతో ఆర్కే బీచ్‌కు చేర్చి ప్రజలకు మ్యూజియంగా అందించారు."'
      ],
      noteLabel: 'Verified Fact:',
      noteBody: 'INS Kursura (S20) served 31 years in the Indian Navy (1969–2001) and opened on RK Beach in 2002 as South Asia\'s first submarine museum.',
      routeCtaLabel: 'Add RK Beach to my route',
      routeCtaDur: '4h'
    },
    {
      id: 'punugulu-chutney',
      title: '5 PM Punugulu & Monsoon Chutney',
      titleTe: 'సాయంత్రం 5 గంటల పునుగులు & చట్నీ',
      kind: 'oral',
      category: 'food',
      badgeLabel: 'Personal Account',
      detailBadgeLabel: 'Personal Account · Local Voice',
      badgeIcon: 'forum',
      badgeVariant: 'tertiary',
      location: 'MVP Colony · 3.4 km',
      distanceLabel: 'MVP Colony · 3.4 km away',
      duration: '01:54',
      durationSec: 114,
      initialTime: '00:34',
      initialProgress: 29.8,
      langMeta: '01:54 · తెలుగు + EN',
      audioDialect: 'Original Audio: Telugu (Coastal Dialect)',
      image: 'https://upload.wikimedia.org/wikipedia/commons/4/49/Punugulu_with_chutney.JPG',
      fallbackImage: './assets/images/punugulu-street-food.jpg',
      imageCredit: 'Photo via Wikimedia Commons',
      imageAlt: 'Fresh Andhra punugulu fritters served with spicy peanut and coconut chutney',
      summary: 'Padma akka explains why evening beach-road stalls ferment batter with leftover idli rice and roast peanuts fresh every hour.',
      shortSummary: 'Padma akka explains why evening beach-road stalls ferment batter with leftover idli rice and roast peanuts fresh every hour.',
      speakerInitials: 'PA',
      speakerName: 'Padma Akka',
      speakerRole: 'Evening street-food stall owner · Recorded in తెలుగు',
      transcriptEn: [
        '"Good punugulu wait for the sea breeze at five o\'clock. We fold finely chopped ginger, green chilli, and cumin into lightly sour idli batter so the shell puffs crisp while the center stays cloud-soft."',
        '"Never let peanut chutney sit too long—we dry-roast a fresh batch every hour and temper it with curry leaves right as college crowds walk in."'
      ],
      transcriptTe: [
        '"మంచి పునుగులకు సాయంత్రం 5 గంటల సముద్రపు గాలి తోడవ్వాలి. కొద్దిగా పులిసిన ఇడ్లీ పిండిలో అల్లం, పచ్చిమిర్చి, జీలకర్ర కలిపి వేస్తే బయట కరకరలాడుతూ లోపల మెత్తగా ఉంటాయి."',
        '"వేరుశెనగ చట్నీని ఎప్పుడూ నిల్వ ఉంచము—ప్రతి గంటకు తాజాగా వేయించి కరివేపాకుతో తాలింపు పెడతాము."'
      ],
      noteLabel: 'Personal Account:',
      noteBody: 'Culinary tradition shared by MVP Colony and RK Beach Road evening vendors. Peak freshness is between 5:30 PM and 7:30 PM.',
      routeCtaLabel: 'Open evening food & coast loop',
      routeCtaDur: '4h'
    }
  ],

  routes: {
    '2h': {
      name: 'Quick Old Town Walk',
      meta: '2 stops · 3.8 km · 14 min transit',
      badge: '2 hrs · 2 stops',
      budget: 'Under ₹600',
      transport: 'Auto + Walk',
      summaryRoute: 'Kurupam Market → Ross Hill Church',
      distance: '3.8 km · Auto & Walk',
      allow: ['2h']
    },
    '4h': {
      name: 'Afternoon Heritage & Coast Loop',
      meta: '3 stops · 11.4 km · 45 min transit',
      badge: '4 hrs · 3 stops',
      budget: 'Under ₹1,200',
      transport: 'Auto + Walk',
      summaryRoute: 'Kurupam Market → Ross Hill Church → RK Beach Sunset',
      distance: '11.4 km · Auto & Walk',
      allow: ['2h', '4h']
    },
    'full': {
      name: 'Full-Day Vizag & Coast Trail',
      meta: '4 stops · 29.9 km · 1 hr 20 min transit',
      badge: '8 hrs · 5 stops',
      budget: 'Under ₹2,400',
      transport: 'Car & Walk',
      summaryRoute: 'Kurupam Market → Ross Hill → Submarine Museum → Yarada → Etikoppaka',
      distance: '38.2 km · Car & Walk',
      allow: ['2h', '4h', 'full']
    }
  },

  stops: [
    {
      id: 'kurupam-market',
      minDur: '2h',
      time: '15:30 – 16:30',
      title: 'Kurupam Market Spice Lanes',
      transit: 'Start · 0 km',
      cost: 'Free walk (optional ₹60 tea/snacks)',
      verified: true,
      description: 'Walk Old Town\'s 1920s spice merchants and listen to Rao garu\'s 2-min audio story on sea-salt trade.',
      storyId: 'kurupam-spice',
      actionLabel: 'Play Local Voice',
      tags: ['heritage', 'market', 'spice', 'old town', 'one town', 'history', 'walk']
    },
    {
      id: 'ross-hill',
      minDur: '2h',
      time: '16:45 – 17:45',
      title: 'Ross Hill Church & Harbour Overlook',
      transit: '3.8 km · 14 min auto',
      cost: 'Free entry',
      verified: false,
      description: 'Panoramic harbour view from one of Vizag\'s three sacred hills; quiet breeze before sunset.',
      storyId: null,
      tags: ['view', 'sunset', 'church', 'hill', 'heritage', 'harbour']
    },
    {
      id: 'rk-beach',
      minDur: '4h',
      time: '18:05 – 19:30',
      title: 'RK Beach & Punugulu Stalls',
      transit: '7.6 km · 18 min auto',
      cost: 'Beach free · INS Kursura ~₹70 · Punugulu ~₹80–₹120',
      verified: false,
      description: 'Evening walk past INS Kursura Submarine Museum followed by hot punugulu and coconut chutney.',
      storyId: 'ins-kursura',
      altStoryId: 'punugulu-chutney',
      actionLabel: 'Open Local Voice',
      tags: ['beach', 'evening', 'food', 'punugulu', 'submarine', 'kursura', 'sunset', 'craft']
    },
    {
      id: 'yarada-headland',
      minDur: 'full',
      time: '10:00 – 12:30',
      title: 'Yarada Headland & Fishing Cove',
      transit: '18.5 km · Morning',
      cost: 'Beach entry ~₹30 · snacks ~₹200',
      verified: false,
      description: 'Morning coastal drive to Yarada Beach with Satyam Naidu\'s oral history of the cliffside lamp.',
      storyId: 'yarada-lamp',
      actionLabel: 'Hear Coastal Story',
      tags: ['beach', 'coast', 'morning', 'yarada', 'lighthouse', 'lamp', 'nature']
    }
  ],

  defaultBookmarks: ['yarada-lamp', 'kurupam-spice'],

  promptSuggestions: [
    { label: 'Vizag lo evening food?', prompt: 'Vizag lo evening best local food?' },
    { label: 'Plan under ₹500', prompt: 'Plan my trip under 500 rs' },
    { label: 'INS Kursura history', prompt: 'History of INS Kursura Submarine' },
    { label: 'Etikoppaka crafts', prompt: 'Etikoppaka craft workshops' }
  ],

  assistantAnswers: [
    {
      match: ['budget', '500', 'cheap', 'low budget', 'rupee', 'rs'],
      reply: 'Budget Vizag plan (est. ₹220–₹350 total): start with a free walk through Kurupam Market Spice Lanes, take a bus or shared auto to Ross Hill Church (free entry) for sunset, then finish at RK Beach Road for hot punugulu (~₹80–₹100).',
      linkLabel: 'Open 2-Hr Route',
      linkHref: './travel-agent.html?dur=2h',
      linkIcon: 'route'
    },
    {
      match: ['trim', '2 hour', '2 hr', 'short', 'quick'],
      reply: 'Done! I trimmed your Visakhapatnam plan to 2 hours: start at Kurupam Market Spice Lanes (15:30) and finish at Ross Hill Church overlooking the harbour before sunset (3.8 km total).',
      linkLabel: 'Open 2-Hr Route',
      linkHref: './travel-agent.html?dur=2h',
      linkIcon: 'route'
    },
    {
      match: ['yarada', 'lamp', 'lighthouse', 'fact'],
      reply: 'Fact check: The Yarada cliffside oil lamp story is an Oral Tradition passed down by local fishing families. Verified maritime records confirm the Dolphin\'s Nose Lighthouse was commissioned in 1957.',
      linkLabel: 'Read Yarada Story',
      linkHref: './story-detail.html?id=yarada-lamp&from=voice-assistant.html',
      linkIcon: 'forum'
    },
    {
      match: ['kursura', 'submarine', 'navy', 'rk beach'],
      reply: 'Verified Fact: INS Kursura (S20) served 31 years in the Indian Navy before opening on RK Beach in 2002 as South Asia\'s first submarine museum. Best visited around 4:30 PM before sunset.',
      linkLabel: 'Open Kursura Story',
      linkHref: './story-detail.html?id=ins-kursura&from=voice-assistant.html',
      linkIcon: 'verified'
    },
    {
      match: ['etikoppaka', 'craft', 'toy', 'lacquer', 'wood', 'artisan'],
      reply: 'Etikoppaka toys are GI-tagged lacquerware carved from soft Ankudu wood and colored with natural turmeric, indigo, and tree resin dyes. It\'s a 1.5-hour drive southwest of Visakhapatnam.',
      linkLabel: 'Open Craft Story',
      linkHref: './story-detail.html?id=etikoppaka-craft&from=voice-assistant.html',
      linkIcon: 'verified'
    },
    {
      match: ['food', 'punugulu', 'bajji', 'eat', 'snack', 'chutney', 'dinner'],
      reply: 'Try hot punugulu and mirchi bajji along RK Beach Road or MVP Colony after 5:30 PM—vendors ferment batter with sour idli rice and grind fresh peanut chutney every hour.',
      linkLabel: 'Play Food Story',
      linkHref: './story-detail.html?id=punugulu-chutney&from=voice-assistant.html',
      linkIcon: 'restaurant'
    },
    {
      match: ['kurupam', 'spice', 'market', 'old town', 'one town'],
      reply: 'Kurupam Market in One Town dates back to the 1920s sea-salt and Guntur chilli trade. Hear third-generation merchant Rao garu share his family ledger stories.',
      linkLabel: 'Open Spice Ledger',
      linkHref: './story-detail.html?id=kurupam-spice&from=voice-assistant.html',
      linkIcon: 'verified'
    },
    {
      match: ['full day', '8 hour', '8 hr', 'expand', 'all day'],
      reply: 'I expanded your route to a Full-Day Vizag & Coast Trail: Yarada Headland in the morning, Kurupam Market, Ross Hill Church, and RK Beach Submarine Museum + punugulu by dusk.',
      linkLabel: 'Open Full-Day Route',
      linkHref: './travel-agent.html?dur=full',
      linkIcon: 'route'
    }
  ]
};
