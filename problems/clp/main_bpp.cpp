/*
 * main_bpp.cpp
 *
 * Problema de carga de multiples contenedores identicos (3D Bin Packing Problem, MCLP):
 * todas las cajas se deben cargar en el menor numero de contenedores L x W x H.
 *
 * Los contenedores se cargan uno a uno con BSG (como en BSG_ULD) y la solucion se mejora
 * vaciando contenedores: las cajas del contenedor menos cargado se insertan en los demas
 * con ruina y reconstruccion; si sobran cajas y caben en un contenedor, el cambio se acepta
 * igual (aumenta la suma de los cuadrados de los volumenes cargados, Fleszar y Hindi 2002),
 * lo que prepara la eliminacion del contenedor en los intentos siguientes.
 */

#include <iostream>
#include <fstream>
#include <sstream>
#include <map>
#include <algorithm>
#include <numeric>
#include <set>
#include <random>
#include <array>
#include <cmath>
#include <chrono>
#include "args.hxx"
#include "clpState.h"
#include "VCS_Function.h"
#include "Greedy.h"
#include "DoubleEffort.h"
#include "BSG.h"
#ifdef BSG_HIGHS
#include "Highs.h"
#endif

using namespace std;
using namespace clp;

/** tiempo real (segundos) para los limites T y T_milp; BSG sigue usando clock() para su limite por contenedor */
static double wall_time(){ return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }

// ejemplo: BSG_BPP problems/clp/benchs/MPV/c1_50_1.txt -t 0.1 -T 10

/** carga de un contenedor */
struct Load {
	vector<int> boxes;      //cajas cargadas de cada tipo
	double volume;          //volumen cargado
	bool feasible;
	vector<Block::PlacedBox> placed;  //cajas ubicadas
};

//contenedor (sin recortes, sin peso maximo)
static ULD bin;
//lineas del archivo de la instancia (desde 0) con las cajas de cada tipo
static vector< vector<int> > type_items;

/**
 * Lee la instancia: linea "n L W H" y luego una linea "l w h" por caja. Los archivos de las
 * instancias de Martello, Pisinger y Vigo (2000) tienen varias instancias, cada una precedida
 * por una linea de tres numeros (la primera es el numero de la instancia): se lee la
 * instancia inst (desde 1). Las cajas identicas se agrupan en tipos. Con rot, las cajas se
 * pueden rotar en las 6 orientaciones; con rot_z, solo en torno al eje vertical (la altura
 * queda vertical); si no, la orientacion es fija.
 */
static vector<int> read_instance(const string& file, bool rot, bool rot_z, int inst){
	ifstream in(file.c_str());
	if(!in){
		cerr << "No se pudo abrir el archivo " << file << endl;
		exit(1);
	}
	int n=0;
	string line;
	while(getline(in, line)){
		stringstream ss(line);
		vector<long> f; long x;
		while(ss >> x) f.push_back(x);
		if(f.size()==4){ n=f[0]; bin.L=f[1]; bin.W=f[2]; bin.H=f[3]; break; }
		if(f.size()==3 && f[0]!=inst){
			//se salta la instancia: linea "n L W H" y n cajas
			getline(in, line);
			stringstream s2(line); int m; s2 >> m;
			for(int i=0; i<m; i++) getline(in, line);
		}
	}
	if(n==0){ cerr << "Instancia no encontrada" << endl; exit(1); }
	//una caja por linea: "l w h" y opcionalmente el peso y la capacidad de carga (carga maxima que puede recibir)
	map<vector<double>, int> type;
	vector<int> left;
	for(int i=0; i<n; ){
		if(!getline(in, line)){ cerr << "Instancia incompleta" << endl; exit(1); }
		stringstream ss(line);
		vector<double> d; double x;
		while(ss >> x) d.push_back(x);
		if(d.empty()) continue;
		if(d.size()!=3 && d.size()!=5){ cerr << "Linea de caja invalida: " << line << endl; exit(1); }
		if(!type.count(d)){
			int t=clpState::types.size();
			type[d]=t;
			BoxShape* bs=new BoxShape(t, t, (long) d[0], (long) d[1], (long) d[2], rot, rot, rot || rot_z,
					d.size()==5? d[3] : 0.0);
			if(d.size()==5) bs->maxload=d[4];
			clpState::types.push_back(bs);
			left.push_back(0);
			type_items.push_back(vector<int>());
		}
		left[type[d]]++;
		type_items[type[d]].push_back(i);
		i++;
	}
	return left;
}

static double volume_of(const vector<int>& b){
	double v=0;
	for(size_t t=0; t<b.size(); t++) v += (double) b[t]*clpState::types[t]->getVolume();
	return v;
}

static bool none(const vector<int>& b){ return count(b.begin(), b.end(), 0)==(int)b.size(); }

static int n_boxes(const vector<int>& b){ return accumulate(b.begin(), b.end(), 0); }

/** beneficio de las cajas b (volumen^kappa, ver --kappa) */
static double profit_of(const vector<int>& b){
	if(clpState::box_profit.empty()) return volume_of(b);
	double v=0;
	for(size_t t=0; t<b.size(); t++) v += (double) b[t]*clpState::box_profit[t];
	return v;
}

//criterio de aceptacion de la insercion: beneficio cargado (si no, volumen)
static bool accept_profit=true;

/** la carga ld (de las mismas cajas disponibles) es mejor que old */
static bool better(const Load& ld, const Load& old){
	if(!ld.feasible) return false;
	if(!accept_profit) return ld.volume > old.volume;
	double p1=profit_of(ld.boxes), p0=profit_of(old.boxes);
	return p1 > p0*(1+1e-12) || (p1 >= p0*(1-1e-12) && ld.volume > old.volume);
}

/**
 * Cota inferior del numero de contenedores (orientacion fija; con rotaciones, la cota
 * continua): maximo entre la cota continua y las cotas L1 y L2 de Martello, Pisinger y Vigo
 * (2000). L1: las cajas que no caben de a dos lado a lado en las dimensiones i y j se apilan en
 * la dimension k, lo que da un problema unidimensional acotado con la cota de Martello y Toth.
 * L2: a L1 se agrega el volumen de las cajas grandes y pequenas que no cabe en el espacio
 * libre de los contenedores de L1.
 */
static int lower_bound(const vector<int>& left){
	double V=(double) bin.L*bin.W*bin.H;
	int lb = (int) ceil(volume_of(left)/V - 1e-9);
	vector< array<long,3> > items;
	for(const BoxShape* b : clpState::types){
		if(!left[b->type]) continue;
		for(int o=1; o<6; o++) if(b->is_valid(o)) return lb;
		for(int c=0; c<left[b->type]; c++) items.push_back({b->getL(0), b->getW(0), b->getH(0)});
	}
	long D[3]={bin.L, bin.W, bin.H};
	for(int k=0; k<3; k++){
		//dimension k: apilamiento; dimensiones i, j: las cajas no caben de a dos
		int i=(k+1)%3, j=(k+2)%3;
		vector<long> d;
		for(auto& s : items) if(2*s[i] > D[i] && 2*s[j] > D[j]) d.push_back(s[k]);
		long C=D[k];
		long l1=0;
		for(long p=0; p<=C/2 && !d.empty(); p++){
			//J1: d > C-p; J2: C-p >= d > C/2; J3: C/2 >= d >= p
			long n1=0, n2=0, s3=0, free2=0;
			for(long x : d){
				if(x > C-p) n1++;
				else if(2*x > C){ n2++; free2+=C-x; }
				else if(x >= p) s3+=x;
			}
			long extra = max(0L, (long) ceil((double)(s3 - free2)/C - 1e-9));
			l1 = max(l1, n1+n2+extra);
		}
		lb = max(lb, (int) l1);
		//L2: p en la dimension i, q en la dimension j
		vector<long> P{1}, Q{1};
		for(auto& s : items){
			if(2*s[i] <= D[i]) P.push_back(s[i]);
			if(2*s[j] <= D[j]) Q.push_back(s[j]);
		}
		sort(P.begin(), P.end()); P.erase(unique(P.begin(), P.end()), P.end());
		sort(Q.begin(), Q.end()); Q.erase(unique(Q.begin(), Q.end()), Q.end());
		for(long p : P) for(long q : Q){
			double vol=0, dv=0;
			for(auto& s : items){
				if(s[i] > D[i]-p && s[j] > D[j]-q) dv += s[k];
				else if((2*s[i] > D[i] && 2*s[j] > D[j]) || (s[i] >= p && s[j] >= q))
					vol += (double) s[0]*s[1]*s[2];
			}
			double free = ((double) C*l1 - dv)*D[i]*D[j];
			lb = max(lb, (int)(l1 + max(0L, (long) ceil((vol - free)/V - 1e-9))));
		}
	}
	return lb;
}

struct Params {
	double alpha, beta, gamma, p, delta, min_fr, time;
	int max_bl;
	bool fix_knapsack;
};

static long st_bsg=0, st_harvest=0, st_fallback=0;

//bins distintos (por cantidades de cada tipo) generados en la construccion y el SWO (con --pool o --milp)
static map< vector<int>, Load > bin_pool;
static bool keep_pool=false;
//--harvest K: de los greedy que ejecuta el BSG en cada llamada de la construccion (cada uno es un
//contenedor completo) se agregan al pool los K mas cargados que lleguen al menos a harvest_thr del mejor
static int harvest_k=0;
//--partition: recombinacion con un modelo de particion (cada caja exactamente una vez) en vez de cubrimiento; no
//saca cajas, asi que es compatible con el soporte vertical
static bool partition_model=false;
static double harvest_thr=0.95;

/**
 * carga un contenedor con las cajas left usando BSG (P.time segundos de busqueda). Las cajas
 * de fixed (si no es NULL) se ubican antes en sus posiciones
 */
static Load load_bsg(const vector<int>& left, const Params& P, const vector<Block::PlacedBox>* fixed=NULL){
	Load res;
	res.boxes.assign(left.size(), 0);
	res.volume=0.0;
	res.feasible=true;
	st_bsg++;

	clpState* s0 = new_state(bin, left, P.min_fr, P.max_bl);
	if(s0->get_n_valid_blocks()==0){ delete s0; return res; }

	if(fixed){
		for(const Block::PlacedBox& p : *fixed){
			const Block* blk=NULL;
			for(const Block* b : s0->valid_blocks)
				if(b->child[0]<0 && b->box_type==p.type && b->getL()==p.xmax-p.xmin &&
						b->getW()==p.ymax-p.ymin && b->getH()==p.zmax-p.zmin){ blk=b; break; }
			if(!blk){ cerr << "ERROR: fixed box not found" << endl; exit(1); }
			AABB a(p.xmin, p.ymin, p.zmin, p.xmax, p.ymax, p.zmax);
			s0->transition(clpAction(*blk, Space(a, bin.L, bin.W, bin.H), p.xmin, p.ymin, p.zmin));
		}
	}

	VCS_Function* vcs = new VCS_Function(clpState::types, s0->left, s0->valid_blocks,
			bin.L, bin.W, bin.H, P.alpha, P.beta, P.gamma, P.p, P.delta, P.fix_knapsack);
	Greedy* gr = new Greedy(vcs);
	BSG* bsg = new BSG(vcs, *gr, 4);
	DoubleEffort* de = new DoubleEffort(*bsg);

	//--harvest: se guardan los contenedores completos de los greedy del BSG (los mas cargados, sin repetir)
	map< vector<int>, Load > cand;
	double best_vol=0.0;
	if(harvest_k>0 && keep_pool && !fixed){
		bsg->on_rollout=[&](const State& st){
			const clpState& c=static_cast<const clpState&>(st);
			double v=c.cont.getOccupiedVolume();
			if(v>best_vol) best_vol=v;
			if(v < harvest_thr*best_vol) return;
			vector<int> b(left.size());
			for(size_t t=0; t<left.size(); t++) b[t]=left[t]-c.left[t];
			if(cand.count(b) || bin_pool.count(b)) return;
			Load ld; ld.boxes=b; ld.volume=v; ld.feasible=c.is_feasible();
			for(const PlacedBlock& pb : c.cont.blocks) pb.block->get_boxes(pb.xmin, pb.ymin, pb.zmin, ld.placed);
			cand.emplace(b, ld);
			//acotar la memoria: si hay demasiados candidatos se descartan los menos cargados
			if((int) cand.size() > 8*harvest_k){
				vector< pair<double, vector<int> > > o;
				for(const auto& kv : cand) o.push_back(make_pair(-kv.second.volume, kv.first));
				sort(o.begin(), o.end());
				for(size_t i=harvest_k; i<o.size(); i++) cand.erase(o[i].second);
			}
		};
	}

	clock_t begin_time=clock();
	streambuf* buf=cout.rdbuf(NULL);
	State* s_copy = s0->clone();
	de->run(*s_copy, P.time, begin_time);
	cout.rdbuf(buf);

	if(!cand.empty()){
		vector< pair<double, vector<int> > > o;
		for(const auto& kv : cand) if(kv.second.volume >= harvest_thr*best_vol && kv.second.feasible) o.push_back(make_pair(-kv.second.volume, kv.first));
		sort(o.begin(), o.end());
		for(size_t i=0; i<o.size() && (int) i<harvest_k; i++)
			if(bin_pool.emplace(o[i].second, cand[o[i].second]).second) st_harvest++;
	}

	clpState* best = de->get_best_state()? static_cast<clpState*>(de->get_best_state()->clone()) : NULL;
	//con un limite muy corto (y el costo del harvest dentro del mismo limite) BSG puede terminar sin completar ningun
	//greedy: entonces se completa un greedy sin limite de tiempo, para no devolver un contenedor vacio
	if(!best || best->cont.blocks.empty()){
		delete best;
		State* g=s0->clone();
		gr->run(*g, HUGE_VAL, clock());
		best=static_cast<clpState*>(g);
		st_fallback++;
	}
	if(best){
		for(size_t t=0; t<left.size(); t++) res.boxes[t] = left[t] - best->left[t];
		res.volume = best->cont.getOccupiedVolume();
		res.feasible = best->is_feasible();
		for(const PlacedBlock& b : best->cont.blocks) b.block->get_boxes(b.xmin, b.ymin, b.zmin, res.placed);
		delete best;
	}
	delete de; delete bsg; delete gr; delete vcs; delete s0;
	return res;
}

/** continua la carga base (con sus cajas fijas en sus posiciones) agregando cajas de extra */
static Load load_more(const Load& base, const vector<int>& extra, const Params& P){
	vector<int> avail = base.boxes;
	for(size_t t=0; t<avail.size(); t++) avail[t]+=extra[t];
	return load_bsg(avail, P, &base.placed);
}

/** verificacion caja por caja: dentro del contenedor, sin intersecciones y cantidades correctas */
static bool check(const vector<Load>& loads, const vector<int>& total){
	vector<int> n(total.size(), 0);
	for(const Load& ld : loads){
		const vector<Block::PlacedBox>& B=ld.placed;
		for(size_t i=0; i<B.size(); i++){
			const Block::PlacedBox& a=B[i];
			n[a.type]++;
			if(a.xmin<0 || a.ymin<0 || a.zmin<0 || a.xmax>bin.L || a.ymax>bin.W || a.zmax>bin.H){
				cerr << "box outside the bin" << endl; return false;
			}
			const BoxShape& s=*clpState::types[a.type];
			bool ok=false;
			for(int o=0; o<6 && !ok; o++)
				ok = s.is_valid(o) && s.getL(o)==a.xmax-a.xmin && s.getW(o)==a.ymax-a.ymin && s.getH(o)==a.zmax-a.zmin;
			if(!ok){ cerr << "invalid orientation" << endl; return false; }
			AABB ai(a.xmin, a.ymin, a.zmin, a.xmax, a.ymax, a.zmax);
			for(size_t j=i+1; j<B.size(); j++){
				AABB bj(B[j].xmin, B[j].ymin, B[j].zmin, B[j].xmax, B[j].ymax, B[j].zmax);
				if(ai.strict_intersects(bj)){ cerr << "boxes intersect" << endl; return false; }
			}
			//--support area: al menos min_overlap de la base se apoya directamente en las caras superiores de otras cajas
			if(clpState::area_support && a.zmin>0){
				double direct=0;
				for(size_t j=0; j<B.size(); j++){
					if(j==i || B[j].zmax!=a.zmin) continue;
					long dx=min(a.xmax, B[j].xmax)-max(a.xmin, B[j].xmin), dy=min(a.ymax, B[j].ymax)-max(a.ymin, B[j].ymin);
					if(dx>0 && dy>0) direct+=(double) dx*dy;
				}
				if(direct < clpState::min_overlap*(double)(a.xmax-a.xmin)*(a.ymax-a.ymin)-1e-9){ cerr << "box without support" << endl; return false; }
			}
		}
	}
	if(Block::load_bearing || bin.max_weight<HUGE_VAL){
		for(const Load& ld : loads){
			vector<Block::LBItem> items;
			double wt=0;
			for(const Block::PlacedBox& a : ld.placed){
				items.push_back(Block::LBItem{a.xmin, a.ymin, a.zmin, a.xmax, a.ymax, a.zmax, clpState::types[a.type]->weight});
				wt+=clpState::types[a.type]->weight;
			}
			if(wt > bin.max_weight*(1+1e-9)){ cerr << "bin over the maximum weight" << endl; return false; }
			if(!Block::load_bearing) continue;
			vector<double> load;
			Block::item_loads(items, load);
			for(size_t i=0; i<items.size(); i++)
				if(load[i] > clpState::types[ld.placed[i].type]->maxload*(1+1e-6)+1e-6){ cerr << "box over its load capacity" << endl; return false; }
		}
	}
	if(n!=total){ cerr << "wrong number of boxes" << endl; return false; }
	return true;
}

/**
 * Saca de la carga ld cajas que no tienen nada encima, de arriba hacia abajo, hasta sacar
 * la proporcion p del volumen cargado (el resto de la carga sigue siendo factible)
 */
static mt19937 rng(1);
static bool random_ruin=false;

static Load ruin(const Load& ld, double p){
	const vector<Block::PlacedBox>& B=ld.placed;
	vector<bool> gone(B.size(), false);
	double removed=0;
	while(removed < p*ld.volume){
		int best=-1, n_free=0;
		for(size_t i=0; i<B.size(); i++){
			if(gone[i]) continue;
			bool covered=false;
			for(size_t j=0; j<B.size() && !covered; j++){
				if(gone[j] || j==i) continue;
				if(B[j].zmin >= B[i].zmax &&
						min(B[i].xmax, B[j].xmax) > max(B[i].xmin, B[j].xmin) &&
						min(B[i].ymax, B[j].ymax) > max(B[i].ymin, B[j].ymin)) covered=true;
			}
			if(covered) continue;
			//aleatoria: una caja al azar entre las que no tienen nada encima
			if(random_ruin){ if(uniform_int_distribution<int>(0, n_free++)(rng)==0) best=i; }
			else if(best<0 || B[i].zmax > B[best].zmax) best=i;
		}
		if(best<0) break;
		gone[best]=true;
		removed += (double)(B[best].xmax-B[best].xmin)*(B[best].ymax-B[best].ymin)*(B[best].zmax-B[best].zmin);
	}

	Load res=ld;
	res.placed.clear();
	res.boxes.assign(ld.boxes.size(), 0);
	res.volume=0;
	for(size_t i=0; i<B.size(); i++){
		if(gone[i]) continue;
		res.placed.push_back(B[i]);
		res.boxes[B[i].type]++;
		res.volume += (double)(B[i].xmax-B[i].xmin)*(B[i].ymax-B[i].ymin)*(B[i].zmax-B[i].zmin);
	}
	return res;
}

//contadores (linea "stats")
static long st_swo=0, st_elim=0, st_partial=0, st_tries=0, st_ruin=0, st_scratch=0;
//etapas de la insercion
static bool stage_scratch=false, stage_ruin=true;
static vector<double> ruin_rhos={0.3, 0.6, 0.9};

/** contenedores de mayor a menor volumen libre */
static vector<int> by_free_volume(const vector<Load>& loads){
	vector<int> order(loads.size());
	iota(order.begin(), order.end(), 0);
	stable_sort(order.begin(), order.end(), [&](int a, int b){ return loads[a].volume < loads[b].volume; });
	return order;
}

/**
 * Inserta las cajas de pool en los contenedores cargados (sin agregar contenedores): para
 * cada proporcion rho, se saca rho del volumen de cada contenedor (ver ruin) y se reconstruye
 * (de mayor a menor volumen libre) dejando fijas las cajas que quedaron y agregando las del
 * pool. El cambio de cada contenedor se acepta si carga mas volumen. Con --scratch, antes se
 * recarga cada contenedor desde cero con sus cajas y las del pool.
 * pool queda con las cajas que no se insertaron.
 */
static void insert(vector<Load>& loads, vector<int>& pool, const Params& P){
	auto take=[&](int i, const Load& ld, const vector<int>& avail){
		loads[i]=ld;
		for(size_t t=0; t<pool.size(); t++) pool[t]=avail[t]-ld.boxes[t];
	};

	if(stage_scratch)
		for(int i : by_free_volume(loads)){
			if(none(pool)) return;
			vector<int> avail=loads[i].boxes;
			for(size_t t=0; t<avail.size(); t++) avail[t]+=pool[t];
			Load ld=load_bsg(avail, P);
			if(better(ld, loads[i])){ take(i, ld, avail); st_scratch++; }
		}

	vector<double> rhos=ruin_rhos;
	if(random_ruin) rhos={uniform_real_distribution<double>(0.2, 0.9)(rng)};
	if(stage_ruin)
		for(double rho : rhos){
			if(none(pool)) return;
			for(int i : by_free_volume(loads)){
				if(none(pool)) return;
				Load base = ruin(loads[i], rho);
				vector<int> avail=pool;
				for(size_t t=0; t<pool.size(); t++) avail[t] += loads[i].boxes[t]-base.boxes[t];
				Load ld = load_more(base, avail, P);
				if(!better(ld, loads[i])) continue;
				vector<int> all=avail;
				for(size_t t=0; t<all.size(); t++) all[t]+=base.boxes[t];
				take(i, ld, all);
				st_ruin++;
			}
		}
}

/** suma de los cuadrados de los volumenes cargados (relativos al contenedor) */
static double sum_squares(const vector<Load>& loads){
	double V=(double) bin.L*bin.W*bin.H, s=0;
	for(const Load& ld : loads) s += (ld.volume/V)*(ld.volume/V);
	return s;
}

/** archivo de columnas: tipos de caja (con las cajas de cada tipo en el archivo de la instancia) */
static void write_types(ostream& out, const vector<int>& total){
	out << "types " << clpState::types.size() << " " << bin.L << " " << bin.W << " " << bin.H << endl;
	for(size_t t=0; t<clpState::types.size(); t++){
		const BoxShape* b=clpState::types[t];
		out << t << " " << b->getL(0) << " " << b->getW(0) << " " << b->getH(0) << " " << total[t];
		for(int i : type_items[t]) out << " " << i;
		out << endl;
	}
}

/** una columna: el contenedor con sus cajas ubicadas; mult = veces que aparece en la solucion final */
static void write_bin(ostream& out, const Load& ld, int mult){
	out << "bin " << mult << " " << ld.placed.size() << " " << ld.volume << endl;
	for(const Block::PlacedBox& b : ld.placed)
		out << b.type << " " << b.xmin << " " << b.ymin << " " << b.zmin << " "
			<< b.xmax-b.xmin << " " << b.ymax-b.ymin << " " << b.zmax-b.zmin << endl;
}

#ifdef BSG_HIGHS
static bool lp_cover(const vector<const Load*>& cols, const vector<int>& total, double& z, vector<double>& x, vector<double>& pi, vector<double>& rc, double tlim=kHighsInf);

/** modelo del cubrimiento: min sum(x) s.a. sum_j a_tj x_j >= total_t (una columna por contenedor distinto, una fila por tipo de caja) */
static HighsModel cover_model(const vector<const Load*>& cols, const vector<int>& total, bool integer){
	const int m=cols.size(), nt=total.size();
	HighsModel model;
	HighsLp& lp=model.lp_;
	lp.num_col_=m; lp.num_row_=nt;
	lp.col_cost_.assign(m, 1.0);
	lp.col_lower_.assign(m, 0.0);
	lp.col_upper_.assign(m, kHighsInf);
	lp.row_lower_.assign(total.begin(), total.end());
	if(partition_model) lp.row_upper_.assign(total.begin(), total.end());
	else lp.row_upper_.assign(nt, kHighsInf);
	//matriz por columnas (start_ ya trae el primer 0 de HiGHS: se reinicia explicitamente)
	lp.a_matrix_.format_=MatrixFormat::kColwise;
	lp.a_matrix_.num_col_=m; lp.a_matrix_.num_row_=nt;
	lp.a_matrix_.start_.clear(); lp.a_matrix_.index_.clear(); lp.a_matrix_.value_.clear();
	lp.a_matrix_.start_.push_back(0);
	for(int j=0; j<m; j++){
		for(int t=0; t<nt; t++) if(cols[j]->boxes[t]>0){
			lp.a_matrix_.index_.push_back(t);
			lp.a_matrix_.value_.push_back(cols[j]->boxes[t]);
		}
		lp.a_matrix_.start_.push_back(lp.a_matrix_.index_.size());
	}
	if(integer) lp.integrality_.assign(m, HighsVarType::kInteger);
	return model;
}

/**
 * Contenedores de una solucion x del cubrimiento. Las cajas que quedan cubiertas de mas se sacan de los ultimos
 * contenedores elegidos (quitar una caja no hace infactible un contenedor: no hay restricciones de soporte, por eso
 * --milp y --adapt exigen --support none). Retorna false si algun tipo de caja queda sin cubrir.
 */
static bool cover_solution(const vector<const Load*>& cols, const vector<double>& x, const vector<int>& total, vector<Load>& res){
	vector<Load> bins;
	for(size_t j=0; j<cols.size(); j++)
		for(long k=0, n=llround(x[j]); k<n; k++) bins.push_back(*cols[j]);
	for(size_t t=0; t<total.size(); t++){
		int have=0;
		for(const Load& b : bins) have+=b.boxes[t];
		int ex=have-total[t];
		if(ex<0 || (partition_model && ex>0)) return false;
		for(int i=(int)bins.size()-1; i>=0 && ex>0; i--){
			Load& b=bins[i];
			for(int q=(int)b.placed.size()-1; q>=0 && ex>0; q--)
				if(b.placed[q].type==(int) t){ b.placed.erase(b.placed.begin()+q); b.boxes[t]--; ex--; }
		}
	}
	res.clear();
	for(Load& b : bins){
		if(b.placed.empty()) continue;
		b.volume=volume_of(b.boxes);
		res.push_back(b);
	}
	return true;
}

/**
 * Recombinacion por cobertura de conjuntos (set covering): elige, entre todos los contenedores distintos
 * generados (bin_pool, mas los de la solucion), los que cubren las cajas con el menor numero de
 * contenedores (MILP, HiGHS). La mejor solucion actual es el punto de partida (warm start). Las cajas
 * que quedan cubiertas de mas se sacan de los ultimos contenedores elegidos (quitar una caja no hace
 * infactible un contenedor: no hay restricciones de soporte). Retorna true si loads mejora.
 */
static bool milp_cover(vector<Load>& loads, const vector<int>& total, double tlim, size_t& n_cols, double& t_milp){
	map< vector<int>, int > in_best;
	for(const Load& ld : loads){ bin_pool.emplace(ld.boxes, ld); in_best[ld.boxes]++; }
	vector<const Load*> cols;
	vector<double> x0;
	for(const auto& kv : bin_pool){
		if(none(kv.first)) continue;
		cols.push_back(&kv.second);
		map< vector<int>, int >::const_iterator it=in_best.find(kv.first);
		x0.push_back((it==in_best.end())? 0.0 : it->second);
	}
	const int m=cols.size();
	n_cols=m;

	HighsModel model=cover_model(cols, total, true);

	Highs highs;
	highs.setOptionValue("output_flag", false);
	highs.setOptionValue("threads", 1);
	highs.setOptionValue("time_limit", max(tlim, 0.05));
	if(highs.passModel(model)!=HighsStatus::kOk) return false;
	HighsSolution start;
	start.col_value=x0;
	highs.setSolution(start);
	double t0=wall_time();
	highs.run();
	t_milp=wall_time()-t0;
	const vector<double>& x=highs.getSolution().col_value;
	if(getenv("BPP_DEBUG")) cerr << "milp status " << highs.modelStatusToString(highs.getModelStatus()) << " obj " << highs.getInfo().objective_function_value
		<< " cols " << m << " sol " << x.size() << endl;
	if((int)x.size()!=m) return false;

	vector<Load> res;
	if(!cover_solution(cols, x, total, res) || res.size()>=loads.size()) return false;
	loads=res;
	return true;
}
/**
 * relajacion lineal del cubrimiento (o de la particion) sobre las columnas: valor z, x de cada columna, precios
 * duales pi de cada tipo de caja y costos reducidos rc de cada columna (los del solver, c_j - a_j^T pi >= 0 en el
 * optimo), con limite de tiempo tlim
 */
static bool lp_cover(const vector<const Load*>& cols, const vector<int>& total, double& z, vector<double>& x, vector<double>& pi, vector<double>& rc, double tlim){
	const int nt=total.size();
	HighsModel model=cover_model(cols, total, false);
	Highs highs;
	highs.setOptionValue("output_flag", false);
	highs.setOptionValue("threads", 1);
	if(tlim<kHighsInf) highs.setOptionValue("time_limit", max(tlim, 0.05));
	if(highs.passModel(model)!=HighsStatus::kOk) return false;
	highs.run();
	if(highs.getModelStatus()!=HighsModelStatus::kOptimal) return false;
	const HighsSolution& s=highs.getSolution();
	x=s.col_value; pi=s.row_dual; rc=s.col_dual;
	z=highs.getInfo().objective_function_value;
	double dot=0;
	for(int t=0; t<nt; t++) dot+=pi[t]*total[t];
	if(partition_model){
		//particion (filas =): los precios duales son libres; se elige el signo con el que z = sum_t pi_t d_t
		if(fabs(-dot-z) < fabs(dot-z)) for(double& v : pi) v=-v;
		return true;
	}
	//en un cubrimiento (minimo, >=) los precios duales son >= 0: se corrige el signo si hace falta
	if(dot<0) for(double& v : pi) v=-v;
	for(double& v : pi) if(v<0) v=0;
	return true;
}

/**
 * Recombinacion por cobertura con objetivo: la solucion actual tiene UB contenedores y se busca una con a lo
 * mas UB-1. (1) LP del pool: si ceil(z) >= UB, el pool no tiene una solucion mejor y no hay nada que resolver.
 * (2) Poda por costo reducido: una columna con costo reducido rc > UB-1-z no puede estar en ninguna solucion de
 * a lo mas UB-1 contenedores (z + rc <= valor de la solucion), asi que se elimina. (3) MILP sobre las columnas
 * que quedan con la restriccion sum(x) <= UB-1 (si no hay solucion, el MILP es infactible, casi siempre al
 * instante). Mientras mejore, se repite con el nuevo UB. Equivale al MILP con warm start (mismas soluciones),
 * pero mucho mas rapido: el LP demuestra el optimo en la mayoria de las instancias.
 */
static bool milp_target(vector<Load>& loads, const vector<int>& total, double tlim, size_t& n_cols, double& t_milp, size_t& n_kept, double& z_lp, int& n_lp_proofs, bool& proven){
	double t_start=wall_time();
	auto left=[&](){ return tlim-(wall_time()-t_start); };
	for(const Load& ld : loads) bin_pool.emplace(ld.boxes, ld);
	bool improved_any=false;
	const int nt=total.size();
	n_kept=0; n_lp_proofs=0; proven=false;
	while(left()>0.05){
		const int UB=loads.size();
		vector<const Load*> cols;
		for(const auto& kv : bin_pool) if(!none(kv.first)) cols.push_back(&kv.second);
		n_cols=cols.size();
		double z; vector<double> xlp, pi, rcs;
		if(!lp_cover(cols, total, z, xlp, pi, rcs, left())) break;
		z_lp=z;
		if(ceil(z-1e-6) >= UB){ n_lp_proofs++; proven=true; break; }
		//columnas del incumbente (para el warm start) y columnas que pueden estar en una solucion con <= UB-1 contenedores
		map< vector<int>, int > in_best;
		for(const Load& ld : loads) in_best[ld.boxes]++;
		vector<const Load*> keep;
		vector<double> x0;
		size_t n_prom=0;
		for(size_t j=0; j<cols.size(); j++){
			//costo reducido del solver (Proposicion 1: una columna con rc > UB-1-z no esta en ninguna solucion de <= UB-1)
			double rc=rcs[j];
			if(getenv("BPP_DEBUG")){
				double r2=1.0;
				for(int t=0; t<nt; t++) r2-=pi[t]*cols[j]->boxes[t];
				if(fabs(r2-rc)>1e-6) cerr << "rc mismatch " << rc << " " << r2 << endl;
			}
			bool prom=(rc <= UB-1-z+1e-7);
			map< vector<int>, int >::const_iterator it=in_best.find(cols[j]->boxes);
			if(prom || it!=in_best.end()){
				keep.push_back(cols[j]);
				x0.push_back((it==in_best.end())? 0.0 : it->second);
				if(prom) n_prom++;
			}
		}
		n_kept=n_prom;
		if(n_prom==0) break;
		const int m=keep.size();
		HighsModel model=cover_model(keep, total, true);
		Highs highs;
		highs.setOptionValue("output_flag", false);
		highs.setOptionValue("threads", 1);
		highs.setOptionValue("time_limit", max(left(), 0.05));
		if(highs.passModel(model)!=HighsStatus::kOk) break;
		HighsSolution start;
		start.col_value=x0;
		highs.setSolution(start);
		highs.run();
		const vector<double>& x=highs.getSolution().col_value;
		if(getenv("BPP_DEBUG")) cerr << "milp_target UB " << UB << " z " << z << " cols " << cols.size() << " kept " << m << " status "
			<< highs.modelStatusToString(highs.getModelStatus()) << " sol " << x.size() << endl;
		if((int)x.size()!=m) break;
		vector<Load> res;
		if(!cover_solution(keep, x, total, res)) break;
		if((int)res.size()>=UB){ proven=(highs.getModelStatus()==HighsModelStatus::kOptimal); break; }
		loads=res;
		improved_any=true;
	}
	t_milp=wall_time()-t_start;
	return improved_any;
}

#endif

int main(int argc, char** argv){

	args::ArgumentParser parser("********* BSG-BPP *********.", "BSG Solver for the 3D bin packing problem (identical bins).");
	args::HelpFlag help(parser, "help", "Display this help menu", {'h', "help"});
	args::ValueFlag<double> _min_fr(parser, "double", "Minimum volume occupied by a block (proportion). Default: 0.98", {"min_fr"});
	args::ValueFlag<int> _max_bl(parser, "int", "Maximum number of blocks. Default: 500", {"max_bl"});
	args::ValueFlag<double> _maxtime(parser, "double", "Timelimit of the search in each bin in the construction (seconds, without the block generation). Default: 0.02", {'t', "timelimit"});
	args::ValueFlag<double> _improve_time(parser, "double", "Timelimit of BSG in the improvement phase, relative to -t. Default: 1", {"improve_time"});
	args::ValueFlag<double> _budget(parser, "double", "Total time budget in seconds, recombination included: the search uses --budget_frac of it and the recombination (needs HiGHS) the rest, at least 0.5 s. Replaces -T and --milp", {"budget"});
	args::ValueFlag<double> _tau_frac(parser, "double", "Caps the time per bin (-t) at this fraction of the search time divided by the lower bound on the number of bins, so that one construction takes about that fraction of the search time on any size", {"tau_frac"});
	args::Flag _load_bearing(parser, "load_bearing", "Load bearing: the load that each box receives from the boxes above (each box passes its weight plus its load to the boxes that support it directly, in proportion to the contact area) cannot exceed its capacity (fifth column of the instance). Needs --support area", {"load_bearing"});
	args::ValueFlag<double> _max_weight(parser, "double", "Maximum weight per bin (fourth column of the instance). Default: no limit", {"max_weight"});
	args::ValueFlag<double> _budget_frac(parser, "double", "With --budget: fraction of the budget for the search. Default: 0.8", {"budget_frac"});
	args::ValueFlag<double> _total_time(parser, "double", "Total timelimit (seconds). Default: 60", {'T', "total_time"});
	args::ValueFlag<double> _alpha(parser, "double", "Alpha parameter. Default: 2.4407", {"alpha"});
	args::ValueFlag<double> _beta(parser, "double", "Beta parameter. Default: 2.2652", {"beta"});
	args::ValueFlag<double> _gamma(parser, "double", "Gamma parameter. Default: 0.3896", {"gamma"});
	args::ValueFlag<double> _p(parser, "double", "p parameter. Default: 0.0164", {'p'});
	args::ValueFlag<double> _kappa(parser, "double", "Profit of each box: volume^kappa (relative to the bin), to load the large boxes first. Default: 2", {"kappa"});
	args::Flag _accept_volume(parser, "accept_volume", "Insertion: accept the reload of a bin if it loads more volume (default: more profit)", {"accept_volume"});
	args::Flag _no_swo(parser, "no_swo", "Ablation: without the squeaky wheel optimization (repetition of the construction increasing the profit of the boxes of the least loaded bins)", {"no_swo"});
	args::ValueFlag<double> _swo_frac(parser, "double", "Proportion of the total time for the squeaky wheel optimization (the rest: emptying of bins with ruin and recreate). Default: 1", {"swo_frac"});
	args::ValueFlag<double> _swo_rate(parser, "double", "Increase of the profit of the boxes of the least loaded bins. Default: 0.3", {"swo_rate"});
	args::Flag _swo_lim(parser, "swo_lim", "Update the profits with the rule of Lim et al. (2012): every type adds 1 minus the average volume utilization of its bins (instead of the multiplicative rule with noise)", {"swo_lim"});
	args::ValueFlag<double> _swo_sigma(parser, "double", "Standard deviation of the log-normal noise applied to the profits in each repetition. Default: 0.05", {"swo_sigma"});
	args::ValueFlag<double> _swo_bins(parser, "double", "Fraction of the least loaded bins whose box types increase their profit in each repetition (at least one bin). Default: 0.1", {"swo_bins"});
	args::ValueFlag<int> _inst(parser, "int", "Instance in files with several instances (from 1). Default: 1", {'i'});
	args::ValueFlag<string> _columns(parser, "string", "Write the bins generated in the construction and the squeaky wheel optimization (boxes of each type) to this file", {"columns"});
	args::ValueFlag<int> _seed(parser, "int", "Seed of the random numbers (noise of the squeaky wheel optimization, random ruin). Default: 1", {"seed"});
	args::ValueFlag<string> _pool(parser, "string", "Write the distinct bins generated (with their boxes placed; the ones of the final solution are marked) to this file", {"pool"});
	args::ValueFlag<double> _milp(parser, "double", "After the search, recombine all the distinct bins generated with a set covering MILP (HiGHS, warm start with the best solution): time limit of the MILP (seconds, in addition to -T). Default: 0 (disabled). Needs the build with HiGHS", {"milp"});
	args::Flag _adapt(parser, "adapt", "Needs --milp: every --adapt_every seconds solve the LP of the pool; if ceil(z) < bins try the target MILP, and if the LP proves the incumbent optimal for the pool stop the squeaky wheel when z stalls (-T is then the maximum time)", {"adapt"});
	args::ValueFlag<double> _adapt_min(parser, "double", "With --adapt: first LP check (seconds). Default: 6", {"adapt_min"});
	args::ValueFlag<double> _adapt_every(parser, "double", "With --adapt: seconds between LP checks. Default: 2", {"adapt_every"});
	args::ValueFlag<double> _adapt_stall(parser, "double", "With --adapt: stop after this many seconds without the LP decreasing by 0.01. Default: 6", {"adapt_stall"});
	args::ValueFlag<int> _harvest(parser, "int", "With --milp or --pool: add to the pool the K most loaded complete bins found by the greedy runs inside each BSG call of the construction (distinct, at least --harvest_thr of the best). Default: 0 (only the bin chosen by the BSG)", {"harvest"});
	args::ValueFlag<double> _harvest_thr(parser, "double", "With --harvest: minimum volume relative to the best bin of the call. Default: 0.95", {"harvest_thr"});
	args::Flag _partition(parser, "partition", "With --milp: set partitioning model (every box exactly once) instead of set covering; no box is removed, so it is compatible with --support", {"partition"});
	args::Flag _milp_plain(parser, "milp_plain", "With --milp: plain MILP (minimize the number of bins with a warm start) instead of the target version (LP proof, reduced-cost fixing and sum(x) <= UB-1)", {"milp_plain"});
	args::ValueFlag<string> _support(parser, "string", "Vertical support: none, full (the whole base of every box rests on the floor or on flat tops), corners (the four bottom corners rest on boxes or on the floor, as in BSG_ULD) or area (at least min_overlap, by default 0.7, of the base rests on boxes). Default: none", {"support"});
	args::ValueFlag<double> _min_overlap(parser, "double", "With --support area: minimum proportion of the base of every box that rests on boxes. With --support corners: a box is also supported if this proportion of its base rests on boxes (BSG_ULD). Default: 0.7 with area, 0 otherwise", {"min_overlap"});
	args::Flag _rot(parser, "rot", "The boxes can be rotated (6 orientations). Default: fixed orientation", {"rot"});
	args::Flag _rot_z(parser, "rot_z", "The boxes can be rotated only about the vertical axis (2 orientations)", {"rot_z"});
	args::Flag _corner_anchor(parser, "corner_anchor", "Anchor each space at its closest corner of the bin (default: at the origin)", {"corner_anchor"});
	args::Flag _scratch(parser, "scratch", "Insertion of boxes also with a reload from scratch of each bin", {"scratch"});
	args::Flag _no_ruin(parser, "no_ruin", "Ablation: insertion of boxes without ruin and recreate", {"no_ruin"});
	args::Flag _no_partial(parser, "no_partial", "Ablation: only accept the elimination of a bin (not the partial transfers that increase the sum of squares)", {"no_partial"});
	args::Flag _no_improve(parser, "no_improve", "Ablation: only the sequential construction", {"no_improve"});
	args::ValueFlag<string> _output(parser, "string", "Write the solution to this file (one line per box: bin, item (from 0), x, y, z, l, w, h)", {'o', "output"});
	args::Flag _verbose(parser, "verbose", "Print the bins", {'v', "verbose"});
	args::Positional<std::string> _file(parser, "instance", "Instance file (n L W H, then l w h of each box)");

	try{
		parser.ParseCLI(argc, argv);
	}catch (args::Help&){
		std::cout << parser;
		return 0;
	}catch (args::ParseError& e){
		std::cerr << e.what() << std::endl;
		std::cerr << parser;
		return 1;
	}catch (args::ValidationError& e){
		std::cerr << e.what() << std::endl;
		std::cerr << parser;
		return 1;
	}

	Params P;
	P.alpha=(_alpha)? _alpha.Get() : 2.4407;
	P.beta=(_beta)? _beta.Get() : 2.2652;
	P.gamma=(_gamma)? _gamma.Get() : 0.3896;
	P.p=(_p)? _p.Get() : 0.0164;
	P.delta=1.0;
	P.min_fr=(_min_fr)? _min_fr.Get() : 0.98;
	P.time=(_maxtime)? _maxtime.Get() : 0.02;
	P.max_bl=(_max_bl)? _max_bl.Get() : 500;
	P.fix_knapsack=true;
	double total_time=(_total_time)? _total_time.Get() : 60.0;
	//--budget: tiempo total (busqueda + recombinacion); la recombinacion recibe lo que queda al terminar la busqueda
	const double budget=(_budget)? _budget.Get() : 0.0;
	if(budget>0){
		if(_total_time || _milp){ cerr << "ERROR: --budget replaces -T and --milp" << endl; return 1; }
		total_time=budget*((_budget_frac)? _budget_frac.Get() : 0.8);
	}
	Params Pi=P; Pi.time=P.time*((_improve_time)? _improve_time.Get() : 1.0);
	rng.seed((_seed)? _seed.Get() : 1);
	double milp_time=(_milp)? _milp.Get() : 0.0;
#ifdef BSG_HIGHS
	if(budget>0) milp_time=budget;	//provisorio: se recalcula con el tiempo que queda al terminar la busqueda
#endif
#ifndef BSG_HIGHS
	if(milp_time>0){ cerr << "ERROR: --milp needs the build with HiGHS (cmake finds the package highs)" << endl; return 1; }
#endif
	keep_pool=(bool) _pool || milp_time>0;
	harvest_k=(_harvest)? _harvest.Get() : 0;
	harvest_thr=(_harvest_thr)? _harvest_thr.Get() : 0.95;

	string support=(_support)? _support.Get() : "none";
	if(support!="none" && support!="full" && support!="corners" && support!="area"){ cerr << "Invalid support: " << support << endl; return 1; }
	//la recombinacion por cobertura saca las cajas que quedan cubiertas de mas: con soporte vertical podria dejar cajas sin apoyo
	partition_model=_partition;
	if((milp_time>0 || _adapt) && support!="none" && !partition_model){ cerr << "ERROR: --milp and --adapt need --support none or --partition (removing surplus boxes can leave the boxes above them without support)" << endl; return 1; }
	if(_adapt && !(milp_time>0)){ cerr << "ERROR: --adapt needs --milp" << endl; return 1; }
	clpState::support=(support!="none");
	clpState::corner_support=(support=="corners" || support=="area");
	clpState::area_support=(support=="area");
	Block::load_bearing=_load_bearing;
	if(_load_bearing && support!="area"){ cerr << "ERROR: --load_bearing needs --support area" << endl; return 1; }
	clpState::min_overlap=(_min_overlap)? _min_overlap.Get() : (support=="area"? 0.7 : 0.0);
	clpState::cog_penalty=0.0;
	clpState::cog_greedy=0.0;
	clpState::translate_cog=false;
	Space::origin_anchor=!_corner_anchor;
	accept_profit=!_accept_volume;
	stage_scratch=_scratch; stage_ruin=!_no_ruin;

	double begin_time=wall_time();
	auto elapsed=[&](){ return wall_time()-begin_time; };

	vector<int> left=read_instance(_file.Get(), _rot, _rot_z, (_inst)? _inst.Get() : 1);
	const vector<int> total=left;
	bin.type=0; bin.max_weight=(_max_weight)? _max_weight.Get() : HUGE_VAL; bin.cost=1;
	bin.dev[0]=bin.L; bin.dev[1]=bin.W; bin.dev[2]=bin.H;
	bin.volume=(double) bin.L*bin.W*bin.H;
	int lb=lower_bound(left);
	if(_tau_frac) P.time=min(P.time, _tau_frac.Get()*total_time/max(lb, 1));
	double kappa=(_kappa)? _kappa.Get() : 2.0;
	vector<double> base_profit;
	for(const BoxShape* b : clpState::types)
		base_profit.push_back(bin.volume*pow(b->getVolume()/bin.volume, kappa));
	bool swo=!_no_swo && !_no_improve;
	if(kappa!=1.0 || swo) clpState::box_profit=base_profit;

	//construccion secuencial
	auto construct=[&](){
		vector<int> rest=total;
		vector<Load> res;
		while(!none(rest)){
			Load ld=load_bsg(rest, P);
			if(none(ld.boxes)){ cerr << "ERROR: a box does not fit in the bin" << endl; exit(1); }
			for(size_t t=0; t<rest.size(); t++) rest[t]-=ld.boxes[t];
			if(keep_pool) bin_pool.emplace(ld.boxes, ld);
			res.push_back(ld);
		}
		return res;
	};
	//menos contenedores y, a igual numero, el contenedor menos cargado con menos volumen
	auto min_vol=[&](const vector<Load>& L){ double m=HUGE_VAL; for(auto& l : L) m=min(m, l.volume); return m; };
	auto better_sol=[&](const vector<Load>& a, const vector<Load>& b){
		return a.size()<b.size() || (a.size()==b.size() && min_vol(a) < min_vol(b)); };

	string adapt_info;
	bool lp_stopped=false;		//--adapt: el LP del pool detuvo el SWO
	vector<Load> loads=construct();
	int n_constr=loads.size();
	//contenedores generados (para --columns)
	vector< vector<int> > columns;
	for(const Load& l : loads) columns.push_back(l.boxes);

	//squeaky wheel optimization (Joslin y Clements 1999): se repite la construccion aumentando
	//el beneficio de los tipos de caja de los contenedores menos cargados
	if(swo){
		double swo_time=total_time*((_swo_frac)? _swo_frac.Get() : 1.0);
		double rate=(_swo_rate)? _swo_rate.Get() : 0.3;
		vector<double> w(total.size(), 1.0);
		vector<Load> cur=loads;
		normal_distribution<double> noise(0.0, (_swo_sigma)? _swo_sigma.Get() : 0.05);
		const double bins_frac=(_swo_bins)? _swo_bins.Get() : 0.1;
		//--adapt: parada y reparto del esfuerzo por el LP del pool (ver mas abajo)
		double next_check=(_adapt_min)? _adapt_min.Get() : 6.0, z_best=1e18, t_z=0;
		const double check_every=(_adapt_every)? _adapt_every.Get() : 2.0, stall=(_adapt_stall)? _adapt_stall.Get() : 6.0;
		int n_checks=0, n_amilp=0, n_aimp=0;
		bool stopped=false;
		double last_try_cols=0, last_try_t=-1e9;
		while((int)loads.size()>lb && elapsed()<swo_time){
			if(_swo_lim){
				//Regla de Lim, Ma, Xu y Zhang (2012): el factor de cada tipo aumenta en 1 menos la utilizacion
				//media de los contenedores donde se cargaron sus cajas (aditivo, todos los tipos)
				vector<double> util(total.size(), 0.0);
				for(const Load& l : cur){
					double u=l.volume/bin.volume;
					for(size_t t=0; t<total.size(); t++) util[t]+=u*l.boxes[t];
				}
				for(size_t t=0; t<total.size(); t++){
					if(total[t]>0) w[t]+=1.0-util[t]/total[t];
					clpState::box_profit[t]=base_profit[t]*w[t];
				}
				cur=construct();
				st_swo++;
				for(const Load& l : cur) columns.push_back(l.boxes);
				if(better_sol(cur, loads)) loads=cur;
				continue;
			}
			vector<int> order=by_free_volume(cur);
			int m=max(1, (int) round(bins_frac*cur.size()));
			vector<bool> hit(total.size(), false);
			for(int k=0; k<m; k++)
				for(size_t t=0; t<total.size(); t++) if(cur[order[k]].boxes[t]>0) hit[t]=true;
			for(size_t t=0; t<total.size(); t++){
				if(hit[t]) w[t]*=1.0+rate;
				w[t]*=exp(noise(rng));
				clpState::box_profit[t]=base_profit[t]*w[t];
			}
			cur=construct();
			st_swo++;
			for(const Load& l : cur) columns.push_back(l.boxes);
			if(better_sol(cur, loads)){
				loads=cur;
				if(_verbose) cout << "swo " << elapsed() << " bins " << loads.size() << endl;
			}
#ifdef BSG_HIGHS
			//LP del pool cada check_every s. Si ceil(z) < bins, el LP no descarta una mejora: se prueba el MILP con
			//objetivo (rapido). Si ceil(z) >= bins, el incumbente es optimo para el pool; el SWO solo puede mejorar
			//si el LP baja, asi que se detiene cuando z lleva `stall` s sin bajar mas de 0.01 (y ya paso adapt_min).
			if(_adapt && keep_pool && elapsed()>=next_check){
				next_check=elapsed()+check_every;
				vector<const Load*> cols;
				for(const auto& kv : bin_pool) if(!none(kv.first)) cols.push_back(&kv.second);
				double z; vector<double> xlp, pi, rcs;
				if(lp_cover(cols, total, z, xlp, pi, rcs, 5.0)){
					n_checks++;
					if(z < z_best-0.01){ z_best=z; t_z=elapsed(); }
					//proven: el LP o el MILP demuestran que el pool no tiene una solucion con menos contenedores
					bool proven=((int) ceil(z-1e-6) >= (int) loads.size());
					if(!proven && ((double) cols.size() >= 1.5*last_try_cols || elapsed()-last_try_t > 20.0)){
						last_try_cols=cols.size(); last_try_t=elapsed();
						size_t nc=0, nk=0; double tm=0, zz=0; int pr=0; bool prv=false;
						n_amilp++;
						if(milp_target(loads, total, min(5.0, max(0.5, swo_time-elapsed())), nc, tm, nk, zz, pr, prv)){
							n_aimp++; t_z=elapsed();
							if(_verbose) cout << "adapt-milp " << elapsed() << " bins " << loads.size() << endl;
						}
					}
					if(proven && elapsed()-t_z >= stall){ stopped=true; break; }
				}
			}
#endif
		}
		lp_stopped=stopped;
#ifdef BSG_HIGHS
		if(_adapt){
			ostringstream oa;
			oa << "adapt checks " << n_checks << " milp_calls " << n_amilp << " improvements " << n_aimp << " stopped_by_lp " << (stopped? 1 : 0) << " t_swo_end " << elapsed();
			adapt_info=oa.str();
		}
#endif
		clpState::box_profit=base_profit;
	}
	int n_swo=loads.size();
	if(_columns){
		ofstream out(_columns.Get().c_str());
		out << total.size() << " " << lb;
		for(int x : total) out << " " << x;
		out << endl;
		for(auto& c : columns){ for(int x : c) out << x << " "; out << endl; }
	}
	double t_constr=elapsed();

	//mejora: se vacian los contenedores, del menos al mas cargado. Cuando una pasada completa no
	//cambia la solucion, la ruina pasa a ser aleatoria (cajas y proporcion al azar)
	int fails=0;
	//con --adapt, si el LP detuvo el SWO no hay nada mas que hacer con el tiempo restante
	bool skip_improve=(_adapt && lp_stopped);
	while(!_no_improve && !skip_improve && (int)loads.size()>lb && elapsed()<total_time){
		bool improved=false;
		random_ruin = (fails>0);
		vector<int> order=by_free_volume(loads);
		for(int target : order){
			if(elapsed()>=total_time) break;
			st_tries++;
			vector<int> pool=loads[target].boxes;
			vector<Load> others;
			for(size_t i=0; i<loads.size(); i++) if((int)i!=target) others.push_back(loads[i]);
			double dbg0=volume_of(pool);
			insert(others, pool, Pi);
			if(getenv("BPP_DEBUG")){ double so=0; for(auto& o:others) so+=o.volume; cerr << "before " << dbg0/bin.volume << " after " << volume_of(pool)/bin.volume << " others " << so/bin.volume << endl; }
			if(none(pool)){
				loads=others; st_elim++; improved=true;
				if(_verbose) cout << "elim " << elapsed() << " bins " << loads.size() << endl;
				break;
			}
			//cambio parcial: las cajas que quedan se cargan en un contenedor (si caben todas) y se
			//acepta si aumenta la suma de los cuadrados de los volumenes cargados
			if(_no_partial) continue;
			Load fake; fake.volume=volume_of(pool);
			if(getenv("BPP_DEBUG")) cerr << "target " << loads[target].volume/bin.volume << " pool " << fake.volume/bin.volume << endl;
			others.push_back(fake);
			if(fake.volume > bin.volume || sum_squares(others) <= sum_squares(loads) + 1e-9) continue;
			Load ld=load_bsg(pool, Pi);
			if(!ld.feasible || ld.boxes!=pool) continue;
			others.back()=ld;
			loads=others; st_partial++; improved=true;
			break;
		}
		fails = improved? 0 : fails+1;
		//sin ruina aleatoria no hay mas cambios posibles
		if(!improved && !stage_ruin) break;
	}

	//recombinacion por cobertura de conjuntos de todos los contenedores generados
	string milp_info;
#ifdef BSG_HIGHS
	if(milp_time>0 && !_no_improve && (int)loads.size()<=lb)
		milp_info="milp cols 0 bins "+to_string(loads.size())+" improved 0 t_milp 0 lp -1 kept 0 lp_proof 0 proven 1 (at the lower bound)";
	else if(milp_time>0 && !_no_improve){
		if(budget>0) milp_time=max(0.5, budget-elapsed());
		size_t n_cols=0; double t_milp=0.0;
		ostringstream os;
		size_t n_kept=0; double z_lp=-1; int proofs=0; bool proven_final=false;
		bool better=(_milp_plain)? milp_cover(loads, total, milp_time, n_cols, t_milp) :
			milp_target(loads, total, milp_time, n_cols, t_milp, n_kept, z_lp, proofs, proven_final);
		os << "milp cols " << n_cols << " bins " << loads.size() << " improved " << (better? 1 : 0) << " t_milp " << t_milp;
		if(!_milp_plain) os << " lp " << z_lp << " kept " << n_kept << " lp_proof " << proofs << " proven " << (proven_final? 1 : 0);
		milp_info=os.str();
	}
#endif

	double time=elapsed();
	bool feasible=check(loads, total);
	for(const Load& ld : loads) feasible = feasible && ld.feasible;

	if(_verbose)
		for(size_t i=0; i<loads.size(); i++)
			cout << "bin " << i+1 << ": boxes " << n_boxes(loads[i].boxes) << " utilization "
				<< 100*loads[i].volume/bin.volume << "%" << endl;

	cout << "n_bins " << loads.size() << " lb " << lb << " construction " << n_constr << " swo " << n_swo
		<< " t_construction " << t_constr << " time " << time << endl;
	cout << "stats swo " << st_swo << " elim " << st_elim << " partial " << st_partial << " tries " << st_tries
		<< " ruin " << st_ruin << " scratch " << st_scratch << " bsg_calls " << st_bsg << " harvest " << st_harvest << " fallback " << st_fallback << endl;
	if(!adapt_info.empty()) cout << adapt_info << endl;
	if(!milp_info.empty()) cout << milp_info << endl;

	if(_pool){
		map< vector<int>, int > in_best;
		for(const Load& ld : loads){ bin_pool.emplace(ld.boxes, ld); in_best[ld.boxes]++; }
		ofstream out(_pool.Get().c_str());
		write_types(out, total);
		out << "bins " << bin_pool.size() << endl;
		for(const auto& kv : bin_pool){
			map< vector<int>, int >::const_iterator it=in_best.find(kv.first);
			write_bin(out, kv.second, (it==in_best.end())? 0 : it->second);
		}
	}

	if(_output){
		ofstream out(_output.Get().c_str());
		out << "bin;item;x;y;z;l;w;h" << endl;
		vector<size_t> next(type_items.size(), 0);
		for(size_t i=0; i<loads.size(); i++)
			for(const Block::PlacedBox& b : loads[i].placed)
				out << i << ";" << type_items[b.type][next[b.type]++] << ";"
					<< b.xmin << ";" << b.ymin << ";" << b.zmin << ";"
					<< b.xmax-b.xmin << ";" << b.ymax-b.ymin << ";" << b.zmax-b.zmin << endl;
	}

	if(!feasible){
		cerr << "ERROR: infeasible solution" << endl;
		return 1;
	}
	return 0;
}
