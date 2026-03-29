import { Link } from 'react-router-dom';
import { Search, Scale, MessageSquare, FileText, GitCompare, Zap } from 'lucide-react';
import Card from '@/components/Card';
import Button from '@/components/Button';

export default function Home() {
  const features = [
    {
      icon: <Search className="h-12 w-12 text-blue-600" />,
      title: 'Legal Search',
      description: 'Search through thousands of legal cases and judgements',
      link: '/search',
    },
    {
      icon: <GitCompare className="h-12 w-12 text-blue-600" />,
      title: 'Compare Cases',
      description: 'Compare two legal cases side by side',
      link: '/compare',
    },
    {
      icon: <Scale className="h-12 w-12 text-blue-600" />,
      title: 'Legal Acts',
      description: 'Explore constitutional articles and legal acts',
      link: '/acts',
    },
    {
      icon: <MessageSquare className="h-12 w-12 text-blue-600" />,
      title: 'AI Chatbot',
      description: 'Ask legal questions to our AI assistant',
      link: '/chat',
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-gray-50">
      <div className="max-w-7xl mx-auto px-4 py-16">
        <div className="text-center mb-16">
          <div className="flex items-center justify-center gap-2 mb-4">
            <Zap className="h-8 w-8 text-yellow-500" />
            <span className="text-sm font-semibold text-blue-600 uppercase tracking-wide">
              Powered by Dynamic RAG
            </span>
          </div>
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            AI-Powered Legal Research
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Search cases, compare judgements, and get AI-powered legal insights with AutoCase
          </p>
          <p className="text-sm text-gray-500 mt-2">
            Self-learning system that automatically expands its knowledge base
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mb-12">
          {features.map((feature, index) => (
            <Link key={index} to={feature.link}>
              <Card className="h-full hover:shadow-xl transition-shadow cursor-pointer">
                <div className="flex flex-col items-center text-center space-y-4">
                  {feature.icon}
                  <h3 className="text-xl font-semibold text-gray-800">
                    {feature.title}
                  </h3>
                  <p className="text-gray-600">{feature.description}</p>
                </div>
              </Card>
            </Link>
          ))}
        </div>

        <Card className="bg-gradient-to-r from-blue-600 to-blue-700 text-white mb-8">
          <div className="text-center py-8">
            <Zap className="h-16 w-16 mx-auto mb-4 text-yellow-300" />
            <h2 className="text-3xl font-bold mb-4">Dynamic RAG Technology</h2>
            <p className="text-blue-100 mb-6 max-w-2xl mx-auto">
              Our system automatically fetches and learns from new legal documents when needed. 
              The more you use it, the smarter it gets!
            </p>
            <div className="flex flex-wrap justify-center gap-4 text-sm">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span>Auto-expanding knowledge base</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span>Live document retrieval</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span>Always up-to-date</span>
              </div>
            </div>
          </div>
        </Card>

        <Card className="bg-gradient-to-r from-purple-600 to-purple-700 text-white">
          <div className="text-center py-8">
            <FileText className="h-16 w-16 mx-auto mb-4" />
            <h2 className="text-3xl font-bold mb-4">Generate Case Briefs</h2>
            <p className="text-purple-100 mb-6 max-w-2xl mx-auto">
              Get structured case briefs with facts, arguments, judgements, and legal reasoning
            </p>
            <Link to="/search">
              <Button variant="secondary">Get Started</Button>
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
}
