from django.urls import path
from . import views

urlpatterns = [
    # ─── Core Auth ────────────────────────────────────────────────────────────
    path('', views.home, name='home'),
    path('role-select/', views.role_select, name='role_select'),
    path('login/', views.custom_login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.signup_view, name='signup'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('otp-verify/', views.otp_verify, name='otp_verify'),
    path('reset-password/', views.reset_password, name='reset_password'),

    # ─── Core Dashboard & Tools ───────────────────────────────────────────────
    path('profile/', views.profile, name='profile'),
    path('settings/', views.settings_view, name='settings'),
    path('progress/', views.progress, name='progress'),
    path('contact/', views.contact, name='contact'),

    # ─── Subjects ─────────────────────────────────────────────────────────────
    path('subjects/', views.subjects, name='subjects'),
    path('subjects/add/', views.add_subject, name='add_subject'),
    path('subjects/<int:pk>/delete/', views.delete_subject, name='delete_subject'),

    # ─── Quizzes ──────────────────────────────────────────────────────────────
    path('quizzes/', views.quiz_list, name='quiz_list'),
    path('quiz/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('quiz-game/', views.quiz_game, name='quiz_game'),
    path('quiz-game/generate/', views.generate_quiz_api, name='generate_quiz_api'),

    # ─── Chatbot / AI ─────────────────────────────────────────────────────────
    path('chatbot/', views.chatbot, name='chatbot'),
    path('chatbot/api/', views.chat_api, name='chat_api'),
    path('chatbot/rag/index/', views.rag_index_all, name='rag_index_all'),

    # ─── Notes / Learning Journal ─────────────────────────────────────────────
    path('notes/', views.notes_list, name='notes_list'),
    path('notes/topic/create/', views.note_create_topic, name='note_create_topic'),
    path('notes/topic/<int:topic_id>/', views.note_detail, name='note_detail'),
    path('notes/topic/<int:topic_id>/delete/', views.note_delete_topic, name='note_delete_topic'),
    path('notes/topic/<int:topic_id>/entry/create/', views.note_create_entry, name='note_create_entry'),
    path('notes/entry/<int:entry_id>/edit/', views.note_edit_entry, name='note_edit_entry'),
    path('notes/entry/<int:entry_id>/delete/', views.note_delete_entry, name='note_delete_entry'),

    # ─── EduStream: Teacher ───────────────────────────────────────────────────
    path('edustream/', views.edustream_landing, name='landing'),
    path('edustream/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('edustream/teacher/channel/', views.create_channel, name='create_channel'),
    path('edustream/teacher/upload/video/', views.upload_video, name='upload_video'),
    path('edustream/teacher/upload/notes/', views.upload_notes, name='upload_notes'),
    path('edustream/teacher/videos/', views.teacher_videos, name='teacher_videos'),
    path('edustream/teacher/notes/', views.teacher_notes, name='teacher_notes'),
    path('edustream/teacher/videos/<uuid:video_id>/delete/', views.delete_video, name='delete_video'),
    path('edustream/teacher/notes/<int:note_id>/delete/', views.delete_note, name='delete_note'),
    path('edustream/teacher/playlists/', views.teacher_playlists, name='teacher_playlists'),
    path('edustream/teacher/live/', views.teacher_live_classes, name='teacher_live_classes'),

    # ─── EduStream: Student ───────────────────────────────────────────────────
    path('edustream/student/', views.student_dashboard, name='student_dashboard'),
    path('edustream/student/browse/', views.browse_videos, name='browse_videos'),
    path('edustream/student/video/<uuid:video_id>/', views.video_detail, name='video_detail'),
    path('edustream/student/video/<uuid:video_id>/action/', views.video_action, name='video_action'),
    path('edustream/student/notes/', views.browse_notes, name='browse_notes'),
    path('edustream/student/channels/', views.search_channels, name='search_channels'),
    path('edustream/student/channels/<int:channel_id>/', views.channel_detail, name='channel_detail'),
    path('edustream/student/playlists/', views.my_playlists, name='my_playlists'),
    path('edustream/student/live/', views.live_classes, name='live_classes'),

    # ─── EduStream: Public ────────────────────────────────────────────────────
    path('edustream/watch/<uuid:video_id>/', views.public_watch, name='public_watch'),

    # ─── EduStream: API/AJAX ─────────────────────────────────────────────────
    path('api/like/<uuid:video_id>/', views.api_like_video, name='api_like'),
    path('api/subscribe/<int:channel_id>/', views.api_subscribe, name='api_subscribe'),
    path('api/playlist/add/', views.api_playlist_add, name='api_playlist_add'),
    path('api/playlist/remove/', views.api_playlist_remove, name='api_playlist_remove'),
    path('api/videos/search/', views.api_search_videos, name='api_search_videos'),
    path('api/subjects/<int:subject_id>/topics/', views.api_subjects_topics, name='api_subjects_topics'),
]