import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { gunzipSync } from 'three/addons/libs/fflate.module.js';

const $ = s => document.querySelector(s);
const liteOnly = !$('#model').firstChild;
const lite = liteOnly || new URLSearchParams(location.search).get('lite') === '1';
let layout, maps, gallery, canopy, views, timer, failed = false;
const categories = { land:'公共地标', teach:'教学科研', dorm:'生活服务', sport:'体育运动' };
const aliases = {
  SOUTH_GATE:['南大门','正门'], WEST_GATE:['西门'], EAST_GATE:['东大门','东门门岗'],
  HALL:['礼堂'], ACTIVITY:['大活'], STAFF:['教工公寓'], CLINIC:['医务室'],
  SCI:['科教中心南楼','科教南区'], SCI_EDU:['科教中心北楼','科教北区'],
  TRAINING:['实训楼','实训中心','东门实训中心','东区实训中心'], INNOVATION:['创新楼','东区创新中心'],
  TRACK_E:['主田径场','东操场'], TRACK_W:['桃园操场','西操场'], STAND:['主席台'],
  MEI_FOOD:['梅园食堂','梅园'], TAO_FOOD:['桃园食堂'], LI_FOOD:['李园食堂'],
};
const viewAliases = {
  SouthGuard:['西门卫','南门西门卫','南门门卫'], SouthGuardEast:['东门卫','南门东门卫','南门门卫'],
  LibraryNorth:['图书馆到勤学楼','图书馆北侧','图书馆北面'], LibraryEntry:['图书馆主入口','图书馆正门'],
  MeiyuanEntry:['梅园入口','梅园食堂入口','梅园餐厅门口'], Science:['东区新楼','科教中心','科教中心全景'],
};
function fail(error) {
  if (failed) return;
  failed = true;
  clearTimeout(timer);
  const status = $('#status');
  const phase = status.dataset.phase || '读取页面数据';
  const noGL = phase === '启动 WebGL 2';
  const hint = noGL ? '两种三维模式都需要 WebGL 2。请查看导览图，或开启浏览器硬件加速。' :
    (liteOnly ? '请查看导览图，并检查轻量版文件是否完整。' :
    (error.name === 'TimeoutError' ? '等待超时。可先看平面图，或使用轻量模式。' : '请检查文件是否完整，或切换轻量模式。'));
  $('#stage').textContent = phase + '未完成。' + hint;
  status.dataset.failed = 'true';
  status.hidden = false;
  $('#retry').hidden = noGL || liteOnly;
  if (lite && !liteOnly) {
    $('#retry').href = '?lite=0';
    $('#retry').textContent = '正常模式重试';
  }
  for (const el of document.querySelectorAll('nav,#search,aside,#light,#info,#popular')) el.hidden = true;
  delete $('#campus').dataset.ready;
  console.warn(phase,error);
}

function progress(label) {
  if (failed) throw Error('已停止加载');
  $('#status').dataset.phase = label;
  $('#stage').textContent = label + '…';
  clearTimeout(timer);
  timer = setTimeout(()=>fail(new DOMException(label,'TimeoutError')),20000);
}
function bytes(str) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(str);
  const s = atob(str), data = new Uint8Array(s.length);
  for (let i=0;i<s.length;i++) data[i] = s.charCodeAt(i);
  return data;
}

const picture = $('#picture'), full = $('#picture img'), detail = $('#detail');
$('#plan .close').onclick = event => {
  if ($('#plan').open) { event.preventDefault(); $('#plan').close(); }
};
$('#map').onclick = () => {
  $('#mapzoom').checked = false;
  $('#plan').showModal();
};
$('#mapzoom').onchange = () => {
  const box = $('#plan .scroll');
  box.scrollTo((box.scrollWidth-box.clientWidth)/2, (box.scrollHeight-box.clientHeight)/2);
};
$('#picture button').onclick = () => picture.close();
detail.onclick = () => {
  picture.removeAttribute('data-zoom');
  full.setAttribute('aria-pressed','false');
  full.src = $('#detail img').src;
  picture.showModal();
};
full.onclick = () => {
  const zoom = picture.toggleAttribute('data-zoom');
  full.setAttribute('aria-pressed',String(zoom));
  const box = full.parentElement;
  box.scrollTo((box.scrollWidth-box.clientWidth)/2, (box.scrollHeight-box.clientHeight)/2);
};
full.onkeydown = e => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); full.click(); }
};

function ripples() {
  // Multi-octave tileable tangent-space normals for realistic calm/breeze lake water.
  const n = 256, pixels = new Uint8Array(n*n*4);
  for (let i=0;i<n*n;i++) {
    const u = i%n*2*Math.PI/n, v = Math.floor(i/n)*2*Math.PI/n;
    const swell = Math.sin(4*u + 6*v)*.55 + Math.cos(7*u - 5*v)*.45;
    const mid = Math.sin(15*v + 3*Math.sin(2*u)) + Math.sin(23*v + 4*u);
    const cap = Math.cos(34*u + 42*v)*.45 + Math.sin(52*v - 19*u)*.35;
    const nx = 128 + Math.round((mid*.5 + cap + swell*.4)*14);
    const ny = 128 + Math.round((mid + cap*.8 - swell*.5)*16);
    pixels.set([nx, ny, 248, 255], 4*i);
  }
  const texture = new T.DataTexture(pixels,n,n);
  texture.wrapS = texture.wrapT = T.RepeatWrapping;
  texture.magFilter = T.LinearFilter;
  texture.minFilter = T.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

function makeGrainTexture(seed, mode) {
  // Zero-bundle procedural 256x256 micro-grain / cladding joint texture for PBR bump & shading.
  const n = 256, pixels = new Uint8Array(n*n*4);
  let g = seed >>> 0;
  for (let y=0;y<n;y++) {
    for (let x=0;x<n;x++) {
      g = (Math.imul(g, 1664525) + 1013904223) >>> 0;
      let v = 196 + ((g >>> 26) - 32)*.75;
      if (mode === 'paver') {
        const row = y >> 6;
        const shift = (row & 1) ? 64 : 0;
        const gx = (x + shift) & 127, gy = y & 63;
        const tile = ((row * 31 + (((x + shift) >> 7) * 17)) & 7) - 3.5;
        v = 205 + tile*3.5 + ((g >>> 27) - 16)*.9;
        if (gx < 2 || gy < 2) v = 104;
      } else if (mode === 'plaster') {
        v = 216 + ((g >>> 27) - 16)*.7;
        if (y % 128 === 0 || x % 256 === 0) v -= 24;
      } else {
        v = 88 + (g >>> 26);
      }
      const c = Math.max(0, Math.min(255, Math.round(v)));
      pixels.set([c, c, c, 255], (y*n + x)*4);
    }
  }
  const tex = new T.DataTexture(pixels, n, n);
  tex.wrapS = tex.wrapT = T.RepeatWrapping;
  tex.magFilter = T.LinearFilter;
  tex.minFilter = T.LinearMipmapLinearFilter;
  tex.generateMipmaps = tex.needsUpdate = true;
  return tex;
}

async function finishes(model, renderer, scene, reflUniforms) {
  // The GLB keeps compact solid materials. The viewer supplies ground/wall UVs, PMREM IBL & bump maps.
  const loader = new T.TextureLoader();
  const textures = {};
  await Promise.all(Object.entries(maps).map(async ([key, src]) => {
    const t = await loader.loadAsync('data:image/jpeg;base64,'+src);
    t.colorSpace = T.SRGBColorSpace;
    if (key === 'sky') {
      // Bound the cost of the browser's prefiltered reflection cubemap.
      const small = document.createElement('canvas');
      small.width = 512;
      small.height = 256;
      small.getContext('2d').drawImage(t.image,0,0,512,256);
      t.image = small;
      t.mapping = T.EquirectangularReflectionMapping;
    } else t.wrapS = t.wrapT = T.RepeatWrapping;
    textures[key] = t;
  }));
  // Prefilter sky panorama into a PBR IBL environment cubemap once at startup.
  let envMap = textures.sky;
  if (textures.sky && renderer) {
    const pmrem = new T.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    envMap = pmrem.fromEquirectangular(textures.sky).texture;
    pmrem.dispose();
    scene.environment = envMap;
  }
  textures.stone = makeGrainTexture(127, 'stone');
  textures.plaster = makeGrainTexture(409, 'plaster');
  textures.paver = makeGrainTexture(823, 'paver');
  const waterNormal = ripples();

  // [textureKey, tileMetres, colorHexOrNull, bumpScale, bumpKey]
  const surfaces = {
    Lawn:['grass_ground',4.2,0x6d8748,.055,'grass_ground'],
    Lawn_Axis:['grass_ground',3.4,0x557533,.048,'grass_ground'],
    Turf:['grass_ground',5.0,0x448657,.045,'grass_ground'],
    Turf_Light:['grass_ground',5.0,0x5a9960,.045,'grass_ground'],
    Main_Grass:['grass_ground',5.5,0x758545,.045,'grass_ground'],
    Taoyuan_Turf:['grass_ground',5.5,0x42764e,.045,'grass_ground'],
    Taoyuan_Mown:['grass_ground',5.5,0x528659,.045,'grass_ground'],
    North_Turf:['grass_ground',5.5,0x356549,.040,'grass_ground'],
    North_Turf_Light:['grass_ground',5.5,0x427452,.040,'grass_ground'],
    Sidewalk:['concrete_pavement_02',2.5,0xb6b5ae,.032,'paver'],
    Plaza_Stone:['concrete_pavement_02',3.4,0xd1cec4,.035,'paver'],
    Quay_Granite:['granite_tile_03',3.4,0xbebfbc,.025,'paver'],
    Hall_Setts:['concrete_pavement_02',3.0,0xc0b2a0,.028,'paver'],
    Road_Asphalt:['clean_asphalt',3.4,0x4e5155,.048,'clean_asphalt'],
    Granite:['granite_tile_03',4.4,0xe6ccb8,.024,'granite_tile_03'],
    Entry_Steps:['granite_tile_03',3.0,0xc2c0b9,.022,'paver'],
    Entry_Stone:['granite_tile_03',3.6,0x85827b,.022,'plaster'],
    Embankment:['granite_tile_03',3.4,0xc8c2b6,.026,'plaster'],
    Gate_Monument:['stone',4,0xd6b9aa,.020,'stone'],
    Gate_Tiles:['concrete_pavement_02',3.6,0xd2c6b2,.028,'paver'],
    Gate_Setts:['clean_asphalt',3.6,0x47494c,.035,'clean_asphalt'],
    Limestone:['plaster',4.8,0xe7e1d6,.016,'plaster'],
    South_Limestone:['plaster',4.6,0xe1dfd8,.014,'plaster'],
    Porcelain:['plaster',4.8,0xf2f0e9,.012,'plaster'],
    Lake_Pier:['plaster',4.4,0x686a75,.016,'plaster'],
    Lake_Clay:['plaster',4.8,0xc57044,.014,'plaster'],
    Terracotta:['plaster',5.0,0xb85f38,.014,'plaster'],
    Copper_Tile:['plaster',5.0,0xb45e3a,.010,'plaster'],
    Arena_Fascia:['plaster',4.8,0xe7e5dc,.012,'plaster'],
    Stand_Precast:['plaster',4.4,0xd0ccbf,.016,'plaster'],
    Roof_Metal:['plaster',5.5,0xa8aca9,.020,'plaster'],
    Roof_Zinc:['plaster',5.2,0x8e9694,.020,'plaster'],
    Water:[null,14,0x1e433e,0,null],
  };
  const isGlaze = /^(Glass_|Balcony_Glass|Library_Cap|Mei_(Glass|Shade|Entry|Portal_Glass)|Gate_Guard_Window|Hall_Glazing|West_Glass|Library_(Lake_)?Doors)/;
  const isMetal = /^(Sign_|Stainless|Aluminium|Library_Fascia|Library_Stay|Stand_Rail|Photovoltaic|Arena_Array)/;
  model.traverse(obj => {
    if (!obj.isMesh) return;
    const {geometry, material} = obj;
    const baseName = material.name.split('.')[0];
    if (isGlaze.test(baseName)) {
      material.envMap = envMap;
      material.envMapIntensity = 1.45;
      if (baseName !== 'Glass_Smoke' && baseName !== 'Balcony_Glass') {
        material.roughness = Math.min(material.roughness, .085);
        material.metalness = Math.min(material.metalness, .24);
      } else {
        material.roughness = .10;
        material.metalness = .20;
      }
    } else if (isMetal.test(baseName)) {
      material.envMap = envMap;
      material.envMapIntensity = 1.15;
    } else if (baseName === 'Water') {
      material.envMap = envMap;
      material.envMapIntensity = 1.55;
      material.onBeforeCompile = shader => {
        shader.uniforms.uReflMap = reflUniforms.uReflMap;
        shader.uniforms.uReflMatrix = reflUniforms.uReflMatrix;
        shader.uniforms.uReflMix = reflUniforms.uReflMix;
        shader.uniforms.uReflRipple = reflUniforms.uReflRipple;
        shader.vertexShader = shader.vertexShader
          .replace('#include <common>', '#include <common>\nuniform mat4 uReflMatrix;\nvarying vec4 vReflCoord;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nvReflCoord = uReflMatrix * modelMatrix * vec4(transformed, 1.0);');
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <common>', '#include <common>\nuniform sampler2D uReflMap;\nuniform float uReflMix;\nuniform float uReflRipple;\nvarying vec4 vReflCoord;')
          .replace('#include <tonemapping_fragment>', `
            if (uReflMix > 0.001 && vReflCoord.w > 0.001) {
              vec2 ruv = vReflCoord.xy / vReflCoord.w;
              vec3 wn = normalize(normal);
              vec3 gn = normalize(geometryNormal);
              ruv += (wn.xy - gn.xy) * uReflRipple;
              vec2 edge = smoothstep(vec2(0.0), vec2(0.015), ruv) * smoothstep(vec2(1.0), vec2(0.985), ruv);
              vec3 reflCol = texture2D(uReflMap, clamp(ruv, 0.002, 0.998)).rgb;
              float fres = mix(0.28, 0.94, pow(1.0 - clamp(dot(wn, normalize(vViewPosition)), 0.0, 1.0), 2.6));
              gl_FragColor.rgb = mix(gl_FragColor.rgb, reflCol, clamp(fres * uReflMix * edge.x * edge.y, 0.0, 0.94));
            }
            #include <tonemapping_fragment>
          `);
      };
      material.customProgramCacheKey = () => 'ming-lake-planar-refl-v1';
      material.needsUpdate = true;
    }
    const surface = surfaces[baseName];
    if (!surface) return;
    const [key, metres, color, bumpScale, bumpKey] = surface;
    if (color != null) material.color.setHex(color);
    if (baseName === 'Lawn') {
      // At a campus-wide zoom, a pixel can span several metres. Bias only
      // the underlying soil: offsetting the lake itself submerges the quay.
      material.polygonOffset = true;
      material.polygonOffsetFactor = .065;
      material.polygonOffsetUnits = 3;
    }
    if (key) {
      if (key !== 'plaster') material.color.multiplyScalar(2.15);
      else material.color.multiplyScalar(1.16);
      material.map = textures[key];
      if (bumpKey && bumpScale > 0) {
        material.bumpMap = textures[bumpKey];
        material.bumpScale = bumpScale;
      }
    } else {
      material.normalMap = waterNormal;
      material.normalScale.set(.32, .32);
      material.roughness = .085;
      material.metalness = .16;
    }
    const {position,normal} = geometry.attributes;
    const uv = new Float32Array(position.count*2);
    for (let i=0;i<position.count;i++) {
      const side = Math.abs(normal.getY(i)) < .5;
      uv[i*2] = (side && Math.abs(normal.getX(i))>.7 ? position.getZ(i) : position.getX(i))/metres;
      uv[i*2+1] = (side ? position.getY(i) : position.getZ(i))/metres;
    }
    geometry.setAttribute('uv',new T.BufferAttribute(uv,2));
  });
}

// Share one transparent Cycles rendering across all crowns. Keep the 3D proxy
// for cast shadows; the trunks and per-tree positions come from the GLB.
async function plant(model, scene) {
  const sites = [], proxies = new Set();
  model.traverse(node => {
    const specs = node.userData.crown_specs;
    if (!Array.isArray(specs)) return;
    for (let i=0;i+5<specs.length;i+=6) {
      const [x,y,z,r,h,tint] = specs.slice(i,i+6);
      sites.push({center:new T.Vector3(x,z+h*.67,-y),r,h,tint});
    }
    node.traverse(child => {
      if (child.isMesh && child.material.name.startsWith('Leaf_')) {
        proxies.add(child.material);
      }
    });
  });
  if (!sites.length) return () => {};
  const map = await new T.TextureLoader().loadAsync('data:image/webp;base64,'+canopy);
  map.colorSpace = T.SRGBColorSpace;
  const mat = new T.MeshBasicMaterial({map,alphaTest:.36,alphaToCoverage:true,side:T.DoubleSide});
  const crowns = new T.InstancedMesh(new T.PlaneGeometry(),mat,sites.length);
  crowns.frustumCulled = false;
  const tints = [0x9ab88f,0xd8f0b4,0xdce48c,0xf2f4a8,0xf5be4c,0xeb7836,0x92d4c8];
  sites.forEach(({tint},i)=>crowns.setColorAt(i,new T.Color(tints[tint])));
  scene.add(crowns);
  const matrix = new T.Matrix4(), scale = new T.Vector3();
  return (camera,mode) => {
    // Preserve the solid silhouettes if an entire crown is only a few pixels wide.
    const distant = camera.isOrthographicCamera && camera.right*2/camera.zoom > innerWidth*1.25;
    for (const m of proxies) m.colorWrite = m.depthWrite = distant;
    crowns.visible = !distant;
    if (distant) return;
    const top = Math.abs(camera.matrixWorld.elements[9]);
    mat.color.setHex(mode==='夜景'?0x495874:mode==='夕照'?0xffc088:0xfafdf8);
    sites.forEach(({center,r,h},i)=>{
      // Mirror alternating billboards & vary aspect subtly to break clone regularity.
      const flip = (i & 1) ? -1 : 1;
      const aspect = .94 + ((i * 7) % 11) * .014;
      scale.set(r*2.68*flip*aspect,T.MathUtils.lerp(h*.81,r*2.65,top),1);
      matrix.compose(center,camera.quaternion,scale);
      crowns.setMatrixAt(i,matrix);
    });
    crowns.instanceMatrix.needsUpdate = true;
  };
}

async function loadCampus() {
  let buffer;
  if (lite) {
    // This path does not touch the high-poly model or require *any* decompressor.
    progress('读取轻量体块');
    buffer = bytes($('#lite-model').textContent).buffer;
  } else {
    progress('解压本地模型');
    const compressed = bytes($('#model').textContent);
    if (typeof DecompressionStream === 'function') {
      const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
      buffer = await new Response(stream).arrayBuffer();
    } else {
      buffer = gunzipSync(compressed).buffer;
    }
  }
  $('#model').remove();
  $('#lite-model').remove();
  progress('构建三维场景');
  const model = await new GLTFLoader().parseAsync(buffer, '');
  return model.scene;
}

async function start() {
  progress('读取页面数据');
  ({layout, maps, gallery, canopy} = JSON.parse($('#data').textContent));
  $('#data').remove();
  // A building can have several documented elevations; never discard an earlier view.
  views = new Map();
  for (const v of layout.views || []) {
    if (!v.feature || !gallery[v.name]) continue;
    if (!views.has(v.feature)) views.set(v.feature, []);
    views.get(v.feature).push(v);
  }
  $('h1').textContent = layout.project_name;
  if (lite) {
    document.body.dataset.lite = 'true';
    $('header small').textContent = '轻量导览 · 建筑体块';
  }
  document.title = layout.project_name + ' · 校园三维导览';
  progress('启动 WebGL 2');
  const canvas = $('#campus');
  const context = canvas.getContext('webgl2',{antialias:!lite,alpha:true});
  if (!context) throw Error('WebGL 2 unavailable');
  canvas.addEventListener('webglcontextlost',()=>fail(Error('图形上下文丢失')));
  const renderer = new T.WebGLRenderer({canvas,context,antialias:!lite,alpha:true});
  renderer.setPixelRatio(lite ? 1 : Math.min(2, devicePixelRatio));
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.shadowMap.enabled = !lite;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const model = await loadCampus();
  progress('准备校园材质');
  const scene = new T.Scene();
  const reflMatrix = new T.Matrix4();
  const reflRT = lite ? null : new T.WebGLRenderTarget(768, 768, {
    minFilter: T.LinearFilter, magFilter: T.LinearFilter,
  });
  const reflUniforms = {
    uReflMap: { value: reflRT ? reflRT.texture : null },
    uReflMatrix: { value: reflMatrix },
    uReflMix: { value: 0 },
    uReflRipple: { value: .018 },
  };
  if (!lite) await finishes(model, renderer, scene, reflUniforms);
  scene.add(model);
  const targets = new Map(), materials = new Set(), pickable = [], fine = [], waterMeshes = [];
  let waterY = -1.36;
  model.traverse(obj => {
    if (obj.userData.campus_id) targets.set(obj.userData.campus_id, obj);
    if (!obj.isMesh) return;
    if (obj.material.name.split('.')[0] === 'Water') {
      waterMeshes.push(obj);
      waterY = new T.Box3().setFromObject(obj).max.y;
    }
    // Mullions, bevelled lettering, etc. are subpixel on the full-campus view.
    const tiny = /^(Aluminium|Petals_|Seats|Panel_Joint|Sign_|Stainless|Flag_Stars|Trainer|Denim)/.test(obj.material.name);
    if (tiny) fine.push(obj);
    obj.castShadow = !tiny;
    obj.receiveShadow = true;
    materials.add(obj.material);
    let node = obj;
    while (node && !node.userData.campus_id) node = node.parent;
    if (node) {
      obj.userData.pickId = node.userData.campus_id;
      pickable.push(obj);
    }
  });
  const features = layout.buildings.filter(b => targets.has(b.id));
  if (features.length !== layout.buildings.length) throw Error('模型和蓝图不匹配');
  const bounds = new T.Box3().setFromObject(model);
  const orientTrees = lite ? () => {} : await plant(model,scene);
  progress('绘制校园首帧');
  const center = bounds.getCenter(new T.Vector3());
  const span = Math.max(...bounds.getSize(new T.Vector3()).toArray());
  const ortho = new T.OrthographicCamera(-1,1,1,-1,1,span*6);
  const lens = new T.PerspectiveCamera(50,1,.15,span*6);
  let camera = ortho;
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 1;
  controls.maxDistance = span*4;
  controls.minZoom = .42;
  controls.maxZoom = 35;

  const light = new T.DirectionalLight();
  light.castShadow = true;
  light.shadow.mapSize.set(2048,2048);
  Object.assign(light.shadow.camera, {left:-span*.73, right:span*.73, top:span*.73, bottom:-span*.73, far:span*4});
  light.shadow.normalBias = .56;
  light.shadow.bias = -.00024;
  light.target.position.copy(center);
  const ambient = new T.HemisphereLight(0xf4faff,0xffedde);
  scene.add(light,light.target,ambient);
  const floor = new T.Mesh(new T.PlaneGeometry(span*4,span*4),new T.ShadowMaterial({opacity:.17}));
  floor.rotation.x = -Math.PI/2;
  floor.position.set(center.x,bounds.min.y-5,center.z);
  floor.receiveShadow = true;
  scene.add(floor);
  // Multiple control changes, resizing and lighting often happen in the same frame.
  let pending = false;
  const fogs = {
    '日间': new T.FogExp2(0xdce7ed, .00044),
    '夕照': new T.FogExp2(0xebd2be, .00044),
    '夜景': new T.FogExp2(0x111f32, .00062),
  };
  const reflBgs = {
    '日间': new T.Color(0x9fc2de),
    '夕照': new T.Color(0xc58d78),
    '夜景': new T.Color(0x0b1628),
  };
  const reflPersp = new T.PerspectiveCamera();
  const reflOrtho = new T.OrthographicCamera();
  const reflBias = new T.Matrix4().set(.5,0,0,.5, 0,.5,0,.5, 0,0,.5,.5, 0,0,0,1);
  const reflClip = [new T.Plane(new T.Vector3(0, 1, 0), -waterY + .04)];
  const _camPos = new T.Vector3(), _fwd = new T.Vector3(), _up = new T.Vector3(), _look = new T.Vector3();
  function renderReflection(mode) {
    if (!reflRT || !waterMeshes.length) { reflUniforms.uReflMix.value = 0; return; }
    _camPos.setFromMatrixPosition(camera.matrixWorld);
    if (_camPos.y <= waterY + .08) { reflUniforms.uReflMix.value = 0; return; }
    const vCam = camera === lens ? reflPersp : reflOrtho;
    _fwd.set(0, 0, -1).applyQuaternion(camera.quaternion);
    _up.set(0, 1, 0).applyQuaternion(camera.quaternion);
    _look.copy(_camPos).add(_fwd);
    vCam.position.set(_camPos.x, 2 * waterY - _camPos.y, _camPos.z);
    vCam.up.set(_up.x, -_up.y, _up.z);
    vCam.lookAt(_look.x, 2 * waterY - _look.y, _look.z);
    if (camera === lens) {
      vCam.fov = lens.fov; vCam.aspect = lens.aspect; vCam.near = lens.near; vCam.far = lens.far; vCam.zoom = lens.zoom;
    } else {
      Object.assign(vCam, {left:ortho.left, right:ortho.right, top:ortho.top, bottom:ortho.bottom, near:ortho.near, far:ortho.far, zoom:ortho.zoom});
    }
    if (camera.view?.enabled) {
      vCam.setViewOffset(camera.view.fullWidth, camera.view.fullHeight, -camera.view.offsetX, camera.view.offsetY, camera.view.width, camera.view.height);
    } else vCam.clearViewOffset();
    vCam.updateProjectionMatrix();
    vCam.updateMatrixWorld();
    reflMatrix.copy(reflBias).multiply(vCam.projectionMatrix).multiply(vCam.matrixWorldInverse);
    reflUniforms.uReflMix.value = mode === '夜景' ? .96 : mode === '夕照' ? .76 : .52;
    reflUniforms.uReflRipple.value = mode === '夜景' ? .012 : mode === '夕照' ? .016 : .020;
    for (const w of waterMeshes) w.visible = false;
    floor.visible = false;
    const prevBg = scene.background, prevShadow = renderer.shadowMap.enabled;
    scene.background = reflBgs[mode] || reflBgs['日间'];
    renderer.shadowMap.enabled = false;
    renderer.clippingPlanes = reflClip;
    orientTrees(vCam, mode);
    renderer.setRenderTarget(reflRT);
    renderer.clear();
    renderer.render(scene, vCam);
    renderer.setRenderTarget(null);
    renderer.clippingPlanes = [];
    renderer.shadowMap.enabled = prevShadow;
    scene.background = prevBg;
    floor.visible = true;
    for (const w of waterMeshes) w.visible = true;
  }
  function updateFog() {
    scene.fog = camera === lens ? (fogs[$('select').value] || fogs['日间']) : null;
  }
  function draw() {
    if (pending || failed) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      if (failed) return;
      try {
        camera.updateMatrixWorld();
        updateFog();
        const mode = $('select').value;
        const close = camera === lens || camera.right * 2 / camera.zoom < span*.52;
        for (const obj of fine) obj.visible = close;
        renderReflection(mode);
        orientTrees(camera, mode);
        renderer.render(scene,camera);
        if (context.isContextLost()) throw Error('图形上下文丢失');
        if (!canvas.dataset.ready) {
          clearTimeout(timer);
          $('#status').hidden = true;
          $('#status').dataset.phase = '三维绘制';
          canvas.dataset.ready = 'true';
          for (const el of [nav, $('#search'), $('aside'), $('#light')]) el.hidden = false;
        }
      } catch (error) { fail(error); }
    });
  }
  function lighting() {
    const mode = $('select').value;
    const night = mode === '夜景', warm = mode === '夕照';
    document.body.dataset.mode = mode;
    renderer.toneMappingExposure = night ? 1.15 : warm ? 1.06 : 1.02;
    if ('environmentIntensity' in scene) {
      scene.environmentIntensity = night ? .16 : warm ? .46 : .62;
    }
    if (entryView && !night) {
      // Afternoon light from the plaza, rather than backlighting the recessed door.
      light.position.set(-1, warm ? .42 : .82, -.12);
    } else light.position.set(warm ? -1 : .85, warm ? .5 : 1.25, .62);
    light.position.normalize().multiplyScalar(span*2).add(center);
    light.color.setHex(night ? 0x8dbdff : warm ? 0xffb868 : 0xfff3de);
    light.intensity = night ? .62 : warm ? 3.25 : 2.35;
    ambient.color.setHex(night ? 0x45608a : warm ? 0xffe4c4 : 0xf2f8ff);
    ambient.groundColor.setHex(night ? 0x162235 : warm ? 0x9b7660 : 0xdfd4c6);
    ambient.intensity = night ? .30 : warm ? 1.05 : 1.38;
    for (const m of materials) {
      const base = m.name.split('.')[0];
      if (m.envMap) {
        const isWater = base === 'Water';
        m.envMapIntensity = night ? (isWater ? .32 : .18) : warm ? (isWater ? .95 : .85) : (isWater ? 1.25 : 1.35);
        if (isWater && !lite) m.color.setHex(night ? 0x0b1a2a : warm ? 0x1e383a : 0x1e433e);
      }
      if (base === 'Glass_Smoke' || base === 'Balcony_Glass') {
        m.emissive.setHex(0);
      } else if (base === 'Lamp') {
        m.emissive.setHex(night ? 0xffd07a : 0);
        m.emissiveIntensity = night ? 1.45 : 1.0;
      } else if (/^(Glass_Clear)$/.test(base)) {
        m.emissive.setHex(night ? 0xffcf86 : warm ? 0x3b2612 : 0);
        m.emissiveIntensity = night ? .82 : 1.0;
      } else if (/^(Glass_|Mei_Glass|Hall_Glazing)/.test(base)) {
        m.emissive.setHex(night ? 0xffa642 : warm ? 0x2d1b0c : 0);
        m.emissiveIntensity = night ? .88 : 1.0;
      } else if (/^Sign_/.test(base)) {
        m.emissive.setHex(night ? 0xffb84d : 0);
        m.emissiveIntensity = night ? .78 : 1.0;
      }
    }
    renderer.shadowMap.needsUpdate = true;
    draw();
  }
  const nav = $('nav'), info = $('#info'), results = $('#results'), input = $('input');
  let selected, activeView, entryView = false;
  const outline = layout.boundary_xy || [
    [bounds.min.x,-bounds.min.z],[bounds.min.x,-bounds.max.z],
    [bounds.max.x,-bounds.min.z],[bounds.max.x,-bounds.max.z],
  ];
  function frameCampus() {
    // Fit the projected outline, not the unrotated world bounding box.
    camera.updateMatrixWorld();
    const corners = outline.flatMap(([x,y])=>[bounds.min.y,bounds.max.y].map(z=>
      new T.Vector3(x,z,-y).applyMatrix4(camera.matrixWorldInverse)));
    const rect = new T.Box3().setFromPoints(corners);
    const size = rect.getSize(new T.Vector3());
    const offset = rect.getCenter(new T.Vector3());
    offset.z = 0;
    offset.applyQuaternion(camera.quaternion);
    controls.target.add(offset);
    camera.position.add(offset);
    camera.zoom = Math.min(2*camera.right/size.x*.94,2*camera.top/size.y*.8);
    camera.updateProjectionMatrix();
    controls.update();
  }
  function frameSelection() {
    camera.clearViewOffset();
    if (!selected) return;
    // Place the optical axis in the clear area, not under the mobile sheet.
    const beside = innerWidth > 870 || (innerWidth >= 520 && innerHeight <= 495);
    const left = beside ? info.getBoundingClientRect().right + 12 : 10;
    const right = beside ? $('aside').getBoundingClientRect().left - 12 : innerWidth - 10;
    const top = $('#search').getBoundingClientRect().bottom + 12;
    const bottom = (beside ? nav : info).getBoundingClientRect().top - 12;
    const w = Math.max(100,right-left), h = Math.max(100,bottom-top);
    if (camera === lens) {
      // Blender uses a 36 mm horizontal sensor. Preserve the rendered field
      // across the available width, allowing extra context on portrait screens.
      const pixels = Math.min(w,h*1.65) * (activeView.lens_mm || 35) / 36;
      lens.fov = T.MathUtils.radToDeg(2*Math.atan(innerHeight/(2*pixels)));
    } else {
      const size = Math.max(...selected.size_wh, selected.height || 0, 18);
      camera.zoom = Math.min(controls.maxZoom, 2*camera.right*Math.min(w,h)/innerWidth/(size*1.65));
    }
    camera.setViewOffset(innerWidth,innerHeight,(innerWidth-left-right)/2,(innerHeight-top-bottom)/2,innerWidth,innerHeight);
  }
  function resize() {
    renderer.setSize(innerWidth,innerHeight,false);
    const aspect = innerWidth/innerHeight;
    const width = span*Math.max(1.09, .88*aspect);
    Object.assign(ortho, {left:-width/2, right:width/2, top:width/2/aspect, bottom:-width/2/aspect});
    frameSelection();
    camera.updateProjectionMatrix();
    draw();
  }
  const sides = $('#sides');
  const popular = $('#popular');
  function focus(b, index=0) {
    const group = views.get(b?.id) || [];
    const view = group[index];
    const wasEntry = entryView;
    entryView = b?.template === "library" && Boolean(view?.focus_material);
    if (selected !== b) {
      sides.hidden = group.length < 2;
      sides.replaceChildren();
      if (!sides.hidden) group.forEach((v, i) => {
        const btn = document.createElement('button');
        btn.textContent = v.tab || v.caption || v.name;
        btn.onclick = () => focus(b,i);
        sides.append(btn);
      });
    }
    Array.from(sides.children).forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===index)));
    selected = b;
    document.body.classList.toggle("focused", Boolean(b));
    activeView = view;
    const guard = view?.name === 'SouthGuard' || view?.name === 'SouthGuardEast';
    // Use the actual eye as well as the target: a distant orthographic ray
    // through an entrance can be blocked by unrelated foreground buildings.
    const posed = view?.eye && view.target && (!lite || view.level === false);
    camera = controls.object = posed ? lens : ortho;
    controls.maxPolarAngle = posed ? Math.PI*.56 : Math.PI*.48;
    controls.zoomToCursor = !posed;
    camera.zoom = 1;
    if (posed) {
      const xyz = ([x,y,z]) => new T.Vector3(x,z,-y);
      controls.target.copy(xyz(view.target));
      camera.position.copy(xyz(view.eye));
    } else {
      const target = b ? new T.Box3().setFromObject(targets.get(b.id)).getCenter(new T.Vector3()) : center;
      let dir = b ? [.36,.75,1] : [-.42,.98,1];
      // The massing model lacks entrance detail. Keep its bearing but look down.
      if (view?.eye && view.target) {
        const x = view.eye[0]-view.target[0], z = view.target[1]-view.eye[1];
        dir = [x,Math.hypot(x,z)*.7,z];
      }
      camera.position.set(...dir).normalize().multiplyScalar(span*2).add(target);
      controls.target.copy(target);
    }
    camera.updateProjectionMatrix();
    controls.update();
    if (!b) frameCampus();
    for (const button of nav.children) button.setAttribute('aria-pressed',String(button.value === (b?.id || '')));
    nav.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
    info.hidden = !b;
    popular.hidden = Boolean(b) || !popular.childElementCount;
    if (b) {
      detail.hidden = !view;
      if (view) {
        $('#detail img').src = 'data:image/jpeg;base64,' + gallery[view.name];
        $('#caption').textContent = view.caption || b.name;
        full.alt = (view.caption || b.name) + '近景渲染';
      }
      $('#info small').textContent = categories[b.cat] || '校园设施';
      $('#info h2').textContent = b.name || b.id;
      const ground = ['courts','track','gate'].includes(b.template);
      const metric = ground ? b.size_wh.map(Math.round).join(' × ') : Math.round(b.height || 18);
      $('#info p').textContent = guard ? '南门 · '+view.tab :
        b.stone_wh ? `校名石宽约 ${Math.round(b.stone_wh[0])} 米 · 估算` :
        ground ? `模型范围约 ${metric} 米` : `模型高度约 ${metric} 米`;
      const note = [b.basis && '建模依据：'+b.basis, guard ? '门卫为示意，非现场照片' : '',
        ['Science','EastGate'].includes(view?.name) ? '东区新楼仅示意体量，交付状态待核' : ''].filter(Boolean).join('。');
      $('#basis').textContent = note;
      $('#basis').hidden = !note;
      $('#evidence').textContent = note;
      $('#preview').textContent = view?.caption || b.name;
      info.scrollTop = 0;
    }
    results.hidden = true;
    input.value = '';
    input.blur();
    frameSelection();
    if (entryView !== wasEntry) lighting();
    draw();
  }
  function featureButton(b, extra=false, index=0) {
    const btn = document.createElement('button');
    const label = b ? b.name || b.id : '全校';
    const short = {'西大门':'西门','滨江大礼堂':'大礼堂','大学生活动中心':'活动中心','主体育场':'体育场'}[label];
    if (!extra && short) {
      btn.setAttribute('aria-label', label);
      const longName = document.createElement('span'), shortName = document.createElement('span');
      longName.className = 'long';
      shortName.className = 'short';
      longName.textContent = label;
      shortName.textContent = short;
      btn.append(longName, shortName);
    } else btn.textContent = label;
    btn.value = b?.id || '';
    if (extra) {
      const kind = document.createElement('small');
      kind.textContent = categories[b.cat] || '设施';
      btn.append(kind);
    }
    btn.onclick = () => focus(b,index);
    return btn;
  }
  nav.append(featureButton(), ...features.filter(b=>b.tier==='hero' || b.template==='gate').map(b=>featureButton(b)));
  for (const [id,label] of [['QINXUE','勤学楼'],['MEI_FOOD','梅园全景'],['SCI_EDU','科教中心'],['GYM','体育馆']]) {
    const b = features.find(b=>b.id===id);
    if (!b || !views.has(id)) continue;
    const btn = featureButton(b);
    btn.textContent = label;
    popular.append(btn);
  }
  const normalize = s => s.normalize('NFKC').toLowerCase().replace(/[\s·→]/g,'')
    .replace(/拾壹|十一/g,'11').replace(/[拾十]/g,'10')
    .replace(/[壹贰叁肆伍陆柒捌玖一二三四五六七八九]/g,c=>'壹贰叁肆伍陆柒捌玖一二三四五六七八九'.indexOf(c)%9+1)
    .replace(/南大门/g,'南门').replace(/保安室?|门卫室|值班室|岗亭|门岗/g,'门卫').replace(/宿舍/g,'学生公寓');
  function search() {
    const q = normalize(input.value);
    // A tab/caption can identify a different shot of the same building.
    const rank = values => Math.min(Infinity,...values.filter(Boolean).map(normalize)
      .map(s=>s===q ? 0 : s.startsWith(q) ? 1 : s.includes(q) ? 2 : Infinity));
    const matches = [];
    for (const b of features) {
      const group = views.get(b.id) || [];
      const names = [b.name,b.short_name,b.id,...(b.aliases || []),...(aliases[b.id] || [])];
      const building = rank(names);
      const add = (score,i,label) => {
        const btn = featureButton(b,true,i);
        btn.firstChild.textContent = label;
        matches.push({score,btn});
      };
      if (building < Infinity) add(building,0,b.name);
      group.forEach((v,i)=>{
        const score = rank([v.caption,v.tab,v.name,v.tab && b.name+v.tab,...(viewAliases[v.name] || [])]);
        if (score === Infinity || (building <= score && (q || !i))) return;
        add(score,i,v.caption || v.tab || b.name);
      });
    }
    matches.sort((a,b)=>a.score-b.score);
    results.replaceChildren(...matches.map(m=>m.btn));
    results.scrollTop = 0;
    if (!matches.length) {
      const hint = document.createElement('p');
      hint.textContent = '没有匹配的地点，请换个关键词';
      results.append(hint);
    }
    results.hidden = false;
  }
  input.onfocus = input.oninput = search;
  input.onkeydown = event => { if (event.key === 'Enter' && !event.isComposing && event.keyCode !== 229) results.querySelector('button')?.click(); };
  document.addEventListener('pointerdown', e => { if (!$('#search').contains(e.target)) results.hidden=true; });
  document.addEventListener('keydown', e => {
    if ($('#plan').open || picture.open) return;
    if (e.key === '/' && e.target !== input) { e.preventDefault(); input.focus(); }
    if (e.key === 'Escape') {
      if (!results.hidden) { results.hidden = true; input.blur(); }
      else if (selected) focus();
    }
  });
  const ray = new T.Raycaster();
  let startPoint;
  canvas.addEventListener('pointerdown', e => { startPoint = [e.clientX,e.clientY]; });
  canvas.addEventListener('pointerup', e => {
    if (!startPoint || Math.hypot(e.clientX-startPoint[0],e.clientY-startPoint[1]) > 5) return;
    ray.setFromCamera(new T.Vector2(e.clientX/innerWidth*2-1, 1-e.clientY/innerHeight*2),camera);
    const hit = ray.intersectObjects(pickable,false)[0];
    if (hit) focus(features.find(b=>b.id === hit.object.userData.pickId));
  });
  function zoom(factor) {
    if (camera === lens) {
      const distance = T.MathUtils.clamp(controls.getDistance()/factor,controls.minDistance,controls.maxDistance);
      camera.position.sub(controls.target).setLength(distance).add(controls.target);
      controls.update();
    } else camera.zoom = T.MathUtils.clamp(camera.zoom*factor,controls.minZoom,controls.maxZoom);
    camera.updateProjectionMatrix();
    draw();
  }
  $('#plus').onclick = () => zoom(1.3);
  $('#minus').onclick = () => zoom(1/1.3);
  $('#info button').onclick = () => focus();
  $('select').onchange = lighting;
  resize();
  focus();
  lighting();
  controls.addEventListener('change',draw);
  window.addEventListener('resize', () => { resize(); if (!selected) frameCampus(); });
}

start().catch(fail);
