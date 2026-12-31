(() => {
  'use strict';
  const films = [
  {
    "key": "island",
    "title": "Island & resort",
    "length": "1:51",
    "src": "01-Island-Resort.mp4",
    "mb": 337,
    "chapters": [
      [
        0.0,
        "Island masterplan"
      ],
      [
        8.0,
        "Marina approach"
      ],
      [
        20.0,
        "Resort towers"
      ],
      [
        27.0,
        "Promenade"
      ],
      [
        32.0,
        "Lobby and concierge"
      ],
      [
        44.0,
        "Ocean lounge"
      ],
      [
        49.0,
        "Aquarium spa"
      ],
      [
        55.0,
        "Solar farm and district cooling"
      ],
      [
        60.0,
        "The crescent"
      ],
      [
        66.0,
        "Signature villa"
      ],
      [
        75.0,
        "Overwater villas"
      ],
      [
        81.0,
        "Beach club"
      ],
      [
        87.0,
        "Pool deck and cabanas"
      ],
      [
        97.0,
        "The harbour"
      ]
    ]
  },
  {
    "key": "villa",
    "title": "Signature villa",
    "length": "1:14",
    "src": "02-Signature-Villa.mp4",
    "mb": 136,
    "chapters": [
      [
        0.0,
        "Beachfront arrival"
      ],
      [
        6.0,
        "Private pool"
      ],
      [
        11.0,
        "Living room"
      ],
      [
        22.0,
        "Master suite"
      ],
      [
        30.0,
        "Private lift"
      ],
      [
        39.5,
        "Twin bedroom"
      ],
      [
        49.5,
        "Marble bath"
      ],
      [
        59.5,
        "Balcony and waterfront"
      ],
      [
        68.5,
        "The villa from the bay"
      ]
    ]
  },
  {
    "key": "yacht",
    "title": "Motor yacht",
    "length": "1:10",
    "src": "03-Motor-Yacht.mp4",
    "mb": 123,
    "chapters": [
      [
        0.0,
        "Marina berth"
      ],
      [
        6.0,
        "Stern terrace"
      ],
      [
        10.0,
        "Saloon"
      ],
      [
        16.0,
        "Galley"
      ],
      [
        20.0,
        "Main helm"
      ],
      [
        24.0,
        "Lower deck"
      ],
      [
        28.0,
        "Forward cabin"
      ],
      [
        32.0,
        "En suite"
      ],
      [
        36.0,
        "Twin cabin"
      ],
      [
        45.0,
        "Flybridge"
      ],
      [
        58.0,
        "Foredeck"
      ],
      [
        62.0,
        "Offshore cruise"
      ]
    ]
  },
  {
    "key": "buggy",
    "title": "Autonomous buggy",
    "length": "1:00",
    "src": "04-Autonomous-Buggy.mp4",
    "mb": 114,
    "chapters": [
      [
        0.0,
        "Promenade departure"
      ],
      [
        11.0,
        "On board"
      ],
      [
        16.0,
        "East turn"
      ],
      [
        21.0,
        "Return past the marina"
      ],
      [
        33.0,
        "Along the waterfront"
      ],
      [
        46.0,
        "West turn"
      ],
      [
        51.0,
        "Back to the hotel"
      ]
    ]
  },
  {
    "key": "cruise",
    "title": "Dubai yacht cruise",
    "length": "4:54",
    "src": "05-Dubai-Cruise.mp4",
    "mb": 100,
    "local": true,
    "chapters": [
      [
        0,
        "Dubai Marina"
      ],
      [
        19.267,
        "Bluewaters"
      ],
      [
        49.4,
        "Palm Jumeirah"
      ],
      [
        81.933,
        "Atlantis"
      ],
      [
        108.6,
        "The open Gulf"
      ],
      [
        136.467,
        "Burj Al Arab"
      ],
      [
        168.533,
        "Jumeirah Beach"
      ],
      [
        195.933,
        "Downtown Dubai"
      ],
      [
        224.8,
        "Museum of the Future"
      ],
      [
        240.067,
        "Dubai Frame"
      ],
      [
        262.467,
        "Dubai Creek"
      ]
    ]
  }
];
  const byId = id => document.getElementById(id);
  const dialog = byId('films'), openButton = byId('openFilms');
  const screen = byId('filmScreen'), list = byId('filmList');
  const chapter = byId('filmChapter'), download = byId('filmOriginal');
  const message = byId('filmError'), time = s => Math.floor(Math.round(s)/60) + ':' + String(Math.round(s)%60).padStart(2,'0');
  const release = 'https://github.com/Tejas888-tech/AquaFin-USD/releases/download/walkthroughs-v1/';
  let active = 0, previousHash = '';
  const controls = films.map((film,index) => {
    const li = document.createElement('li');
    const button = document.createElement('button');
    const image = new Image();
    image.src = 'videos/' + film.key + '.jpg';
    image.alt = '';
    const info = document.createElement('span');
    const title = document.createElement('b'), detail = document.createElement('small');
    title.textContent = film.title;
    detail.textContent = film.length + ' · ' + film.chapters.length + ' chapters';
    info.append(title,detail);
    button.append(image,info);
    button.addEventListener('click',() => selectFilm(index,true));
    li.append(button);
    list.append(li);
    return button;
  });
  function play() {
    screen.play().catch(() => { /* The native play control remains available. */ });
  }
  function setFragment(hash) {
    if (location.protocol !== 'file:' && location.hash !== hash) {
      history.replaceState(history.state, '', location.pathname + location.search + hash);
    }
  }
  function selectFilm(index,autoplay) {
    const film = films[index];
    if(dialog.open && index===active && screen.hasAttribute('src')&&!screen.error){
      if(autoplay)play();
      return;
    }
    if (!dialog.open) {
      previousHash = location.hash.startsWith('#film=') ? '' : location.hash;
      dialog.showModal();
    }
    active = index;
    controls.forEach((button,i) => button.setAttribute('aria-pressed', String(index === i)));
    message.hidden = true;
    chapter.replaceChildren(...film.chapters.map(([start,label]) => new Option(time(start) + '  ' + label,start)));
    const url='videos/'+film.src+(film.key==='cruise'?'?v=sailing3':'');
    download.href = film.local ? url : release + film.src;
    if (film.local) download.download = film.src;
    else download.removeAttribute('download');
    const label = film.local ? 'Download MP4' : 'Original MP4';
    byId('filmDownloadLabel').textContent = label + ' · ' + film.mb + ' MB';
    download.setAttribute('aria-label','Download ' + film.title + ' MP4, ' + film.mb + ' MB');
    screen.setAttribute('aria-label',film.title + ' walkthrough');
    screen.poster = 'videos/' + film.key + '.jpg';
    screen.src = url;
    screen.load();
    if (autoplay) play();
    setFragment('#film=' + film.key);
  }
  function syncChapter() {
    if (!dialog.open || document.activeElement === chapter) return;
    const chapters = films[active].chapters;
    let selected = 0;
    while (selected+1 < chapters.length && chapters[selected+1][0] <= screen.currentTime) selected++;
    chapter.selectedIndex = selected;
  }
  screen.addEventListener('timeupdate',syncChapter);
  chapter.addEventListener('blur',syncChapter);
  chapter.addEventListener('change',() => {
    screen.currentTime = Number(chapter.value);
    play();
    screen.focus({preventScroll:true});
  });
  screen.addEventListener('error',() => {
    if (dialog.open && screen.hasAttribute('src') && screen.error) message.hidden=false;
  });
  openButton.addEventListener('click',() => selectFilm(active,true));
  byId('closeFilms').addEventListener('click',() => dialog.close());
  dialog.addEventListener('click',event => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
  });
  dialog.addEventListener('close',() => {
    screen.pause();
    screen.removeAttribute('src');
    screen.load();
    if (location.hash.startsWith('#film=')) setFragment(previousHash);
    if (!dialog.open) openButton.focus({preventScroll:true});
  });
  function followLink() {
    const name = new URLSearchParams(location.hash.slice(1)).get('film');
    const index = films.findIndex(film => name === film.key);
    if (index >= 0) selectFilm(index,false);
    else if (dialog.open) dialog.close();
  }
  window.addEventListener('hashchange',followLink);
  followLink();
})();
