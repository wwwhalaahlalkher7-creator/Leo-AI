import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

const Color _splashBackground = Color(0xFF070B1A);

/// Plays [LeoSplashScreen] once, then cross-fades into the app.
///
/// [builder] is only called after the splash has finished, so the heavy
/// chat page is not built underneath the animation.
class LeoSplashGate extends StatefulWidget {
  const LeoSplashGate({super.key, required this.builder});

  final WidgetBuilder builder;

  @override
  State<LeoSplashGate> createState() => _LeoSplashGateState();
}

class _LeoSplashGateState extends State<LeoSplashGate> {
  bool _finished = false;

  void _onFinished() {
    if (mounted && !_finished) {
      setState(() => _finished = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 450),
      switchInCurve: Curves.easeOut,
      switchOutCurve: Curves.easeIn,
      layoutBuilder: (current, previous) => Stack(
        fit: StackFit.expand,
        children: [...previous, if (current != null) current],
      ),
      child: _finished
          ? KeyedSubtree(
              key: const ValueKey('leo-home'),
              child: widget.builder(context),
            )
          : LeoSplashScreen(
              key: const ValueKey('leo-splash'),
              onFinished: _onFinished,
            ),
    );
  }
}

/// Brand splash: the Leo icon frame appears around the ribbon, the ribbon
/// dissolves, and the letters L-e-o form inside a glowing orbit.
///
/// Tap anywhere to skip. With "reduce motion" enabled it jumps straight to
/// the settled wordmark and holds it briefly.
class LeoSplashScreen extends StatefulWidget {
  const LeoSplashScreen({
    super.key,
    required this.onFinished,
    this.duration = const Duration(milliseconds: 3900),
  });

  final VoidCallback onFinished;
  final Duration duration;

  @override
  State<LeoSplashScreen> createState() => _LeoSplashScreenState();
}

class _LeoSplashScreenState extends State<LeoSplashScreen>
    with SingleTickerProviderStateMixin {
  static const String _ribbonAsset = 'assets/brand/leo_ribbon.png';
  static const List<String> _letters = ['L', 'e', 'o'];

  late final AnimationController _controller;
  bool _started = false;
  bool _finished = false;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: widget.duration)
      ..addStatusListener((status) {
        if (status == AnimationStatus.completed) {
          _finish();
        }
      });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) {
      return;
    }
    _started = true;
    if (MediaQuery.disableAnimationsOf(context)) {
      // Start from the settled wordmark and hold it for ~700 ms.
      _controller.duration = const Duration(milliseconds: 8750);
      _controller.value = 0.92;
    }
    _controller.forward();
  }

  void _finish() {
    if (_finished) {
      return;
    }
    _finished = true;
    widget.onFinished();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: _finish,
      child: Semantics(
        label: 'Leo',
        child: DecoratedBox(
          decoration: const BoxDecoration(color: _splashBackground),
          child: AnimatedBuilder(
            animation: _controller,
            builder: (context, _) => _buildFrame(_controller.value),
          ),
        ),
      ),
    );
  }

  Widget _buildFrame(double t) {
    // Icon frame: fades in around the ribbon, then expands and fades out.
    final frameIn = _seg(t, 0.00, 0.12);
    final frameOut = _seg(t, 0.26, 0.42, Curves.easeInCubic);
    final frameOpacity = frameIn * (1 - frameOut);
    final frameScale = 0.94 + 0.06 * frameIn + 0.14 * frameOut;

    // Ribbon: gentle breathing, then it twists away and dissolves.
    final breathe = _seg(t, 0.00, 0.26, Curves.easeInOut);
    final ribbonOut = _seg(t, 0.30, 0.54, Curves.easeInCubic);
    final ribbonOpacity = 1 - ribbonOut;
    final ribbonScale = (0.96 + 0.04 * breathe) * (1 - 0.45 * ribbonOut);
    final ribbonTurn = -0.5 * ribbonOut;
    final ribbonBlur = 10 * ribbonOut;

    // Orbit ring, horizon glow and tagline.
    final orbit = _seg(t, 0.56, 0.90, Curves.easeInOut);
    final orbitOpacity = _seg(t, 0.56, 0.64) * (1 - 0.35 * _seg(t, 0.90, 1.0));
    final bloom = _seg(t, 0.30, 0.70);
    final tagline = _seg(t, 0.78, 0.92);

    return Stack(
      fit: StackFit.expand,
      children: [
        CustomPaint(
          painter: _CosmosPainter(t: t, bloom: bloom),
        ),
        Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SizedBox(
                width: 300,
                height: 260,
                child: Stack(
                  alignment: Alignment.center,
                  clipBehavior: Clip.none,
                  children: [
                    Positioned.fill(
                      child: CustomPaint(
                        painter: _OrbitPainter(
                          progress: orbit,
                          opacity: orbitOpacity,
                        ),
                      ),
                    ),
                    if (frameOpacity > 0.001)
                      Opacity(
                        opacity: frameOpacity,
                        child: Transform.scale(
                          scale: frameScale,
                          child: const SizedBox(
                            width: 216,
                            height: 216,
                            child: CustomPaint(painter: _TileFramePainter()),
                          ),
                        ),
                      ),
                    if (ribbonOpacity > 0.001)
                      Opacity(
                        opacity: ribbonOpacity,
                        child: Transform.rotate(
                          angle: ribbonTurn,
                          child: Transform.scale(
                            scale: ribbonScale,
                            child: _blurred(
                              ribbonBlur,
                              Image.asset(
                                _ribbonAsset,
                                width: 160,
                                height: 160,
                                filterQuality: FilterQuality.high,
                                errorBuilder: (_, _, _) =>
                                    const SizedBox(width: 160, height: 160),
                              ),
                            ),
                          ),
                        ),
                      ),
                    _buildWordmark(t),
                  ],
                ),
              ),
              const SizedBox(height: 8),
              Opacity(
                opacity: tagline,
                child: Transform.translate(
                  offset: Offset(0, (1 - tagline) * 10),
                  child: const Text(
                    'مساعدك الشخصي المحلي',
                    style: TextStyle(
                      fontSize: 15,
                      letterSpacing: 0.4,
                      color: Color(0xFF9FB0CC),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildWordmark(double t) {
    final letters = <Widget>[];
    for (var i = 0; i < _letters.length; i++) {
      final p = _seg(t, 0.42 + i * 0.07, 0.64 + i * 0.07);
      letters.add(
        Opacity(
          opacity: p,
          child: Transform.translate(
            offset: Offset(0, (1 - p) * 24),
            child: Transform.scale(
              scale: 0.7 + 0.3 * p,
              child: _blurred(
                (1 - p) * 10,
                Text(
                  _letters[i],
                  style: const TextStyle(
                    fontSize: 84,
                    height: 1.0,
                    letterSpacing: 1.5,
                    fontWeight: FontWeight.w700,
                    fontStyle: FontStyle.italic,
                    color: Colors.white,
                    shadows: [Shadow(color: Color(0xAA6B8CFF), blurRadius: 28)],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
    }
    // The app runs right-to-left; the Latin wordmark must stay L-e-o.
    return ExcludeSemantics(
      child: Directionality(
        textDirection: TextDirection.ltr,
        child: ShaderMask(
          blendMode: BlendMode.srcIn,
          shaderCallback: (bounds) => const LinearGradient(
            colors: [Color(0xFF5CC8FF), Color(0xFF8E7BFF), Color(0xFFFFB347)],
            stops: [0.0, 0.55, 1.0],
          ).createShader(bounds),
          child: Row(mainAxisSize: MainAxisSize.min, children: letters),
        ),
      ),
    );
  }
}

double _seg(
  double t,
  double begin,
  double end, [
  Curve curve = Curves.easeOutCubic,
]) {
  final x = ((t - begin) / (end - begin)).clamp(0.0, 1.0).toDouble();
  return curve.transform(x);
}

Widget _blurred(double sigma, Widget child) {
  if (sigma < 0.2) {
    return child;
  }
  return ImageFiltered(
    imageFilter: ui.ImageFilter.blur(sigmaX: sigma, sigmaY: sigma),
    child: child,
  );
}

class _Star {
  const _Star(this.x, this.y, this.radius, this.phase);

  final double x;
  final double y;
  final double radius;
  final double phase;
}

/// Night-sky backdrop: soft vignette, twinkling stars and a horizon glow.
class _CosmosPainter extends CustomPainter {
  const _CosmosPainter({required this.t, required this.bloom});

  final double t;
  final double bloom;

  static final List<_Star> _stars = _buildStars();

  static List<_Star> _buildStars() {
    final random = math.Random(11);
    return List<_Star>.generate(
      46,
      (_) => _Star(
        random.nextDouble(),
        random.nextDouble(),
        0.6 + random.nextDouble() * 1.2,
        random.nextDouble() * math.pi * 2,
      ),
    );
  }

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = const RadialGradient(
          center: Alignment(0, -0.15),
          radius: 1.0,
          colors: [Color(0xFF0E1736), _splashBackground],
        ).createShader(rect),
    );

    final starPaint = Paint();
    for (final star in _stars) {
      final twinkle = 0.5 + 0.5 * math.sin(t * math.pi * 6 + star.phase);
      starPaint.color = Colors.white.withValues(alpha: 0.10 + 0.45 * twinkle);
      canvas.drawCircle(
        Offset(star.x * size.width, star.y * size.height),
        star.radius,
        starPaint,
      );
    }

    if (bloom > 0.001) {
      final glowRect = Rect.fromCenter(
        center: Offset(size.width / 2, size.height * 1.02),
        width: size.width * 1.7,
        height: size.height * 0.5,
      );
      canvas.drawOval(
        glowRect,
        Paint()
          ..shader = RadialGradient(
            colors: [
              const Color(0xFF5B8CFF).withValues(alpha: 0.55 * bloom),
              const Color(0xFF7A5BFF).withValues(alpha: 0.18 * bloom),
              const Color(0x007A5BFF),
            ],
            stops: const [0.0, 0.5, 1.0],
          ).createShader(glowRect),
      );
    }
  }

  @override
  bool shouldRepaint(_CosmosPainter oldDelegate) =>
      oldDelegate.t != t || oldDelegate.bloom != bloom;
}

/// Glowing orbit that sweeps around the wordmark.
class _OrbitPainter extends CustomPainter {
  const _OrbitPainter({required this.progress, required this.opacity});

  final double progress;
  final double opacity;

  @override
  void paint(Canvas canvas, Size size) {
    if (opacity <= 0.001 || progress <= 0.001) {
      return;
    }
    canvas.save();
    canvas.translate(size.width / 2, size.height / 2);
    canvas.rotate(-0.16);

    final rect = Rect.fromCenter(
      center: Offset.zero,
      width: size.width * 0.96,
      height: size.height * 0.56,
    );
    const start = -math.pi * 0.9;
    final sweep = math.pi * 2 * progress;
    final shader = const SweepGradient(
      colors: [
        Color(0x006B8CFF),
        Color(0xFF4FA8FF),
        Color(0xFF9A7BFF),
        Color(0xFFFFA83D),
        Color(0x00FFA83D),
      ],
      stops: [0.0, 0.3, 0.6, 0.85, 1.0],
      transform: GradientRotation(start),
    ).createShader(rect);

    canvas.saveLayer(
      rect.inflate(24),
      Paint()..color = Color.fromRGBO(255, 255, 255, opacity),
    );
    canvas.drawArc(
      rect,
      start,
      sweep,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 7
        ..shader = shader
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 6),
    );
    canvas.drawArc(
      rect,
      start,
      sweep,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.2
        ..strokeCap = StrokeCap.round
        ..shader = shader,
    );
    if (progress < 0.98) {
      final angle = start + sweep;
      final head = Offset(
        rect.width / 2 * math.cos(angle),
        rect.height / 2 * math.sin(angle),
      );
      canvas.drawCircle(
        head,
        5,
        Paint()
          ..color = const Color(0xAAFFE2B0)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5),
      );
      canvas.drawCircle(head, 2.2, Paint()..color = Colors.white);
    }
    canvas.restore(); // saveLayer
    canvas.restore(); // translate/rotate
  }

  @override
  bool shouldRepaint(_OrbitPainter oldDelegate) =>
      oldDelegate.progress != progress || oldDelegate.opacity != opacity;
}

/// The glassy rounded-square frame of the Leo app icon.
class _TileFramePainter extends CustomPainter {
  const _TileFramePainter();

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final rrect = RRect.fromRectAndRadius(
      rect.deflate(6),
      Radius.circular(size.width * 0.225),
    );
    canvas.drawRRect(
      rrect,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [Color(0xFF0C1330), _splashBackground],
        ).createShader(rect),
    );
    final rim = const LinearGradient(
      begin: Alignment.topLeft,
      end: Alignment.bottomRight,
      colors: [Color(0xFF4A8CFF), Color(0xFF8C64FF), Color(0xFFFFAA3C)],
    ).createShader(rect);
    canvas.drawRRect(
      rrect,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 7
        ..shader = rim
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 9),
    );
    canvas.drawRRect(
      rrect,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.4
        ..shader = rim,
    );
  }

  @override
  bool shouldRepaint(_TileFramePainter oldDelegate) => false;
}
